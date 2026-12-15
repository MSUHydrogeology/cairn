"""Isolated project copies and upgrade setup for development and release tests."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from install import scaffold as s
from install._scaffold.config import expand_preset
from tests._repo_root import repository_root

LOCK = "dev/.cairn/cairn-lock.yml"
RECEIPT = "dev/.cairn-upgrade/layout/receipt.json"
OLD = ("tools/board.py", "tools/git_read.py")
NEW = ("dev/tools/board.py", "dev/tools/git_read.py")
ORIGINAL = (b"# original board\n", b"# original git_read\n")
LATEST = (b"# latest board\n", b"# latest git_read\n")
FORK = b"# user's git_read\n"


def _copy_project(source: Path, target: Path) -> Path:
    """Copy a fixture into a fresh directory, keeping links and file modes."""
    assert not target.exists() or not any(target.iterdir())
    shutil.copytree(source, target, symlinks=True, dirs_exist_ok=True)
    admin = target / ".git"
    if admin.exists():
        # Only standalone repositories can move this way. A worktree gitfile
        # would still name the original administration directory.
        assert admin.is_dir() and not admin.is_symlink()
        assert s.write_local_env(target, force=True)[3] == "installed"
    return target


def _put(root: Path, name: str, raw: bytes) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


@pytest.fixture
def install_selected_templates(tmp_path_factory: pytest.TempPathFactory):
    """Build a small locked install for component and upgrade checks.

    Promises:
    - Install the named templates with the selected preset and return the source root.
    """
    def install(target: Path, names, preset: str = "solo-greenfield") -> Path:
        source = tmp_path_factory.mktemp("scaffold-subset")
        templates = source / "templates"
        for name in names:
            _put(templates, name, (CAIRN_ROOT / "templates" / name).read_bytes())
        with_inventory = "core/dev/modules/README.md" in names
        if with_inventory:
            # The public stage route reads its renderer from the selected publisher.
            for name in ("config.py", "install.py"):
                path = f"install/_scaffold/{name}"
                _put(source, path, (CAIRN_ROOT / path).read_bytes())

        profile = s.load_config(CAIRN_ROOT / "install/profiles" / f"{preset}.yml")
        modules, summary = expand_preset(profile)
        axes = summary["axes"]
        tokens = {"project_name": "Demo", "test_command": "pytest"}
        optional = s.select_optional_templates(axes)
        s.create_dev_tree(target)
        s.install_core(templates, target, tokens, axes=axes, preset=preset)
        s.install_skills(templates, target, tokens, preset=preset)
        results = s.install_optional(templates, target, tokens, optional)
        assert [row[0] for row in results] == [target / dst for _, dst in optional]
        # The legacy presets select the test graph, whose shared readers need lock records.
        for src, dst, _ in s.install_manifest(modules):
            if dst.startswith("dev/tools/_source_analysis/"):
                raw = (CAIRN_ROOT / "templates" / src).read_bytes()
                _put(templates, src, raw)
                _put(target, dst, raw)
        if with_inventory:
            s.install_onboarding(templates, target, None, modules=modules)
        assert s.write_install_lockfile(
            target, source, templates, tokens=tokens, modules=modules, optional=optional,
            profile={"preset": preset, "axes": axes},
        ) is not None
        return source

    return install


def _diverge_agents_base(target: Path) -> None:
    """Give the old base and the local edit a first line absent upstream."""
    base = target / "dev" / ".cairn" / "base" / "AGENTS.md"
    installed = target / "AGENTS.md"
    upstream = base.read_bytes()
    previous = b"<!-- previous version -->\n"
    old = previous + upstream
    assert old != upstream
    base.write_bytes(old)
    # The base contains tokens. The installed file already has their values.
    installed.write_bytes(previous + installed.read_bytes() + b"\n<!-- keep me -->\n")
    lock = s.read_lockfile(target)
    rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
    rec["base_hash"] = "sha256:" + s._sha256_hex(base.read_bytes())
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), "-c", "core.fsmonitor=false", "-c", "core.autocrlf=false",
         "-c", "user.name=Layout test", "-c", "user.email=layout@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        stderr=subprocess.PIPE, timeout=20,
    ).decode("utf-8").strip()


def _commit(root: Path, message: str) -> str:
    _git(root, "add", "--all")
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def _digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


@pytest.fixture
def layout(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    for root in (source, target):
        root.mkdir()
        _git(root, "init", "-q")
    names = tuple(f"skills/_lib/{Path(path).name}" for path in OLD)
    for paths, contents in ((OLD, ORIGINAL), (NEW, LATEST)):
        rows = tuple(zip(names, paths, (True, True)))
        _put(source, "bootstrap/_scaffold/config.py", (
            "_CORE_MAPPINGS: tuple = ()\n_MODULE_MAPPINGS: dict = {}\n"
            f"_SKILLS_MAPPINGS: tuple = {rows!r}\n"
        ).encode("utf-8"))
        for name, raw in zip(names, contents):
            _put(source, f"templates/{name}", raw)
        if paths == OLD:
            _put(source, "docs/dev-tour.md", b"Old tour\n")
        else:
            _put(source, "templates/onboarding/dev-tour.md", b"New tour\n")
        revision = _commit(source, str(paths))
        if paths == OLD:
            old_rev = revision
    lock = {"schema": 1, "cairn_commit": old_rev, "modules": [],
            "profile": {"preset": "solo-greenfield"}, "files": []}
    for name, path, base, installed in zip(names, OLD, ORIGINAL, (ORIGINAL[0], FORK)):
        _put(target, path, installed)
        lock["files"].append({"src": name, "dst": path, "verbatim": True,
                              "base_hash": _digest(base), "hash": _digest(installed)})
    _put(target, "tools/project.py", b"# unrelated project tool\n")
    _put(target, "CLAUDE.md", b"@AGENTS.md\nProject wrapper\n")
    lock["files"].append({"src": "core/VENDOR.md", "dst": "VENDOR.md", "verbatim": False})
    _put(target, "dev/modules/onboarding/agent-team-onboarding.md", b"Project onboarding\n")
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "pre-layout project")
    return source, target, old_rev


CAIRN_ROOT = repository_root(Path(__file__))


def _install_from_preset(target: Path, preset: str = "solo-greenfield") -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        f"project_name: Demo\ntest_command: pytest\npreset: {preset}\n"
    )
    return s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])


def _seed_profile(target: Path, **overrides: str) -> Path:
    """Write a complete six-axis dev/.cairn/profile.yml so `init-lock` can run
    (init-lock now requires a committed install-config)."""
    axes = {"age": "greenfield", "size": "small", "complexity": "simple",
            "language": "single", "human_team": "solo", "agent_team": "single"}
    axes.update(overrides)
    lines = ['project_name: "Demo"', 'test_command: "pytest"']
    lines += [f"{k}: {v}" for k, v in axes.items()]
    p = target / "dev" / ".cairn" / "profile.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


# The work-intents module ships its engine as a facade + a sibling
# `_intent/` package -- the canonical split case. It was `lifecycle_metrics.py`
# -> `_lifecycle_metrics/` until the subtraction sweep retired that module;
# the capability under test is the upgrade path for module-internal additions,
# not the module that happens to exemplify it, so the fixture moved rather than
# the file being deleted with its example.
_MODULE = "work-intents"
_PKG_NAMES = ("__init__", "shared", "record_io", "identity", "conflict", "hooks", "cli")
_PKG_DSTS = [f"dev/tools/_intent/{name}.py" for name in _PKG_NAMES]


def _install(target: Path, *, include_report: bool = False) -> None:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n"
        f"modules_add:\n  - {_MODULE}\n" + ("  - doc-drift-prevention\n" if include_report else ""),
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ]) == 0


def _write_lock(target: Path, lock: dict) -> None:
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


def _make_pre_split(target: Path, *, keep_on_disk: tuple[str, ...] = ()) -> None:
    """Mutate a freshly-installed tree to look like a **pre-split adopter**: drop
    the `_lifecycle_metrics/*` package entries from the lockfile and delete the
    on-disk package files, so the lockfile no longer knows the package exists
    (the state an adopter who bootstrapped before the split lands in). The facade
    stays tracked. `keep_on_disk` leaves named dsts on disk (un-tracked) to model
    an occupied-destination collision."""
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] not in _PKG_DSTS]
    _write_lock(target, lock)
    for dst in _PKG_DSTS:
        if dst in keep_on_disk:
            continue
        p = target / dst
        if p.exists():
            p.unlink()


def _prepare_new_core_upgrade(target: Path, dst: str, *, installed: bool = False) -> None:
    """Remove one newly mapped root file from an install to model an older
    adopter before collision handling."""
    if not installed:
        _install(target)
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] != dst]
    _write_lock(target, lock)
    (target / dst).unlink()


_INV_START = "<!-- cairn:generated-modules:start -->"
_INV_END = "<!-- cairn:generated-modules:end -->"
_INV_PATH = "dev/modules/README.md"


def _commit_all(project: Path) -> None:
    subprocess.run(["git", "-C", str(project), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(project), "-c", "user.email=t@example.invalid",
         "-c", "user.name=t", "commit", "-q", "-m", "fixture"], check=True)


def _install_from_tag(
    tmp_path: Path, *, tag: str, selection: str, existing_rules: bytes | None = None,
) -> Path:
    """Install using the tagged source, keeping Git history for the lockfile."""
    clone = tmp_path / "cairn-release"
    subprocess.run(["git", "clone", "-q", str(CAIRN_ROOT), str(clone)], check=True)
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", f"{tag}^{{commit}}"],
                   check=True, capture_output=True)
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    if existing_rules is not None:
        (project / "RULES.md").write_bytes(existing_rules)
    cfg = project / "profile.yml"
    cfg.write_text("project_name: Demo\ntest_command: pytest\n" + selection, encoding="utf-8")
    installer = clone / "install" / "scaffold.py"
    if not installer.is_file():
        installer = clone / "bootstrap" / "scaffold.py"
    subprocess.run([sys.executable, str(installer),
                    "--config", str(cfg), "--target", str(project),
                    "--cairn-root", str(clone), "--allow-dev"],
                   check=True, capture_output=True)
    _commit_all(project)
    return project


def _lock_payload(project: Path) -> dict:
    import json
    text = (project / "dev" / ".cairn" / "cairn-lock.yml").read_text(encoding="utf-8")
    return json.loads("\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")))


def _pinned_checkout(tmp_path: Path) -> Path:
    """A clone of the committed checkout, so no other writer can move the HEAD
    that a layout receipt resolves against."""
    pinned = tmp_path / "cairn-pinned"
    subprocess.run(["git", "clone", "-q", str(CAIRN_ROOT), str(pinned)], check=True)
    return pinned


def _upgrade(project: Path, *args: str, root: Path = CAIRN_ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(root / "install" / "scaffold.py"),
         "upgrade", "--target", str(project), *args],
        capture_output=True, text=True)


def _apply_layout_migration(project: Path, pinned: Path) -> None:
    """Stage a layout migration and apply the receipt the upgrade prints."""
    plan = _upgrade(project, "--stage", root=pinned)
    assert plan.returncode == 0, plan.stdout + plan.stderr
    receipt = re.search(r"--migration-receipt ([0-9a-f]{64})", plan.stdout)
    assert receipt is not None, plan.stdout
    done = _upgrade(project, "--apply", "--migration-receipt", receipt.group(1), root=pinned)
    assert done.returncode == 0, done.stdout + done.stderr
