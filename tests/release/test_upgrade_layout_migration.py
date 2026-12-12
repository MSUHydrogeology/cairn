"""External layout-upgrade promises through the scaffold command.

Guards:
- install._scaffold.cli.main
- install._scaffold.security._assert_safe_write
- install._scaffold.security._remove_unchanged_file
- install._scaffold.security._write_by_replacing
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install/_scaffold/upgrade.py
- install/_scaffold/layout_migration.py
- install/_scaffold/layout_catalog.py
- templates/skills/_lib/git_read.py
- templates/onboarding/dev-tour.md

Whole-file guard reasons:
install/_scaffold/upgrade.py — the migration entry, its plan and apply paths and its refusals run through this file (protected: refusal path stays whole).
install/_scaffold/layout_migration.py — the migration and its unchanged-file removal are this whole file's subject.
install/_scaffold/layout_catalog.py — the migration reads its list of moves from this whole file.
templates/skills/_lib/git_read.py — the upgrade reads git through this whole helper.
templates/onboarding/dev-tour.md — the test moves the tour and checks the installed copy against this whole file.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from install import scaffold
from install._scaffold import layout_migration as migration
from tests._upgrade_fixture import (
    FORK,
    LATEST,
    LOCK,
    NEW,
    OLD,
    ORIGINAL,
    RECEIPT,
    _commit,
    _digest,
    _git,
    _put,
    layout as layout,
)
from tests._windows_programs import make_symlink


def _upgrade(layout, *args: str) -> int:
    source, target, _ = layout
    return scaffold.main(["upgrade", "--cairn-root", str(source), "--target", str(target), *args])


def _receipt(capsys) -> str:
    captured = capsys.readouterr()
    match = re.search(r"--migration-receipt ([0-9a-f]{64})", captured.out)
    assert match is not None, captured
    return match.group(1)


def _printed_layout_apply(output: str) -> tuple[str, ...]:
    match = re.search(
        r"--apply --migration-receipt [0-9a-f]{64}(?: --to (?:[0-9a-f]{40}|[0-9a-f]{64}))?$",
        output, re.MULTILINE,
    )
    return tuple(match.group().split()) if match is not None else ()


@pytest.mark.parametrize("state", ("unchanged", "ancestor", "non-descendant", "tampered", "nested-json"))
def test_pending_transaction_prints_the_command_that_applies_it(layout, capsys, state):
    source, target, _ = layout
    staged = _git(source, "rev-parse", "HEAD")
    assert _upgrade(layout, "--stage") == 0
    original_command = _printed_layout_apply(capsys.readouterr().out)
    assert original_command
    digest = original_command[-1]
    receipt = target / RECEIPT
    if state == "ancestor":
        _put(source, "README.md", b"Later Cairn commit\n")
        _commit(source, "Advance Cairn")
    elif state == "non-descendant":
        _git(source, "commit", "--amend", "-m", "Another Cairn history")
    elif state == "tampered":
        receipt.write_bytes(receipt.read_bytes() + b" ")
    elif state == "nested-json":
        receipt.write_bytes(b"[" * 200_000 + b"]" * 200_000)

    assert _upgrade(layout, "--plan") == 0
    captured = capsys.readouterr()
    resumed = _printed_layout_apply(captured.out)
    if state in ("non-descendant", "tampered", "nested-json"):
        assert not resumed
        assert receipt.exists()
        assert not (target / NEW[0]).exists()
        if state == "nested-json":
            assert captured.out
        else:
            assert captured.err
        if state == "non-descendant":
            assert _upgrade(layout, *original_command) == 2
            assert capsys.readouterr().err == captured.err
        return

    assert resumed == (original_command + ("--to", staged) if state == "ancestor" else original_command)
    assert digest in captured.out
    assert all(path in captured.out for path in (*OLD, *NEW))
    if state == "ancestor":
        assert _upgrade(layout, *original_command) == 2
    assert _upgrade(layout, *resumed) == 0
    assert not receipt.exists()
    assert (target / NEW[0]).read_bytes() == LATEST[0]


def test_layout_migration_resumes_on_either_side_of_lock(layout, capsys, monkeypatch):
    _, target, _ = layout
    old_lock = (target / LOCK).read_bytes()
    assert _upgrade(layout, "--plan", "--to", "HEAD") == 0
    assert not (target / RECEIPT).exists()
    assert _upgrade(layout, "--stage", "--to", "HEAD") == 0
    digest = _receipt(capsys)
    receipt = target / RECEIPT
    original_receipt = receipt.read_bytes()
    resume = ("--apply", "--migration-receipt", digest, "--to", "HEAD")

    receipt.write_bytes(original_receipt + b" ")
    assert _upgrade(layout, *resume) == 2
    receipt.write_bytes(original_receipt)
    assert (target / LOCK).read_bytes() == old_lock
    assert not (target / NEW[0]).exists()

    def stop(*_, **__):
        raise OSError("simulated interruption")

    with monkeypatch.context() as patch:
        patch.setattr(migration, "_replace", stop)
        assert _upgrade(layout, *resume) == 2
    assert (target / LOCK).read_bytes() == old_lock
    assert (target / NEW[0]).read_bytes() == LATEST[0]
    assert (target / OLD[0]).read_bytes() == ORIGINAL[0]
    assert _upgrade(layout, "--stage") == 0
    assert _upgrade(layout, "--finalize") == 2
    assert receipt.read_bytes() == original_receipt

    (target / OLD[0]).write_bytes(b"changed after stage\n")
    assert _upgrade(layout, *resume) == 2
    assert (target / OLD[0]).read_bytes() == b"changed after stage\n"
    (target / OLD[0]).write_bytes(ORIGINAL[0])

    retire = migration._remove_unchanged_file

    def stop_second(path, *args, **kwargs):
        if path.name == "git_read.py":
            stop()
        return retire(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(migration, "_remove_unchanged_file", stop_second)
        assert _upgrade(layout, *resume) == 2
    assert (target / LOCK).read_bytes() != old_lock
    assert not (target / OLD[0]).exists()
    assert (target / OLD[1]).read_bytes() == FORK

    (target / NEW[1]).write_bytes(b"changed output after the lock\n")
    assert _upgrade(layout, *resume) == 2
    assert (target / OLD[1]).read_bytes() == FORK
    (target / NEW[1]).write_bytes(FORK)
    assert _upgrade(layout, *resume) == 0
    assert not receipt.exists()
    assert not any((target / path).exists() for path in OLD)
    assert (target / NEW[1]).read_bytes() == FORK
    assert (target / "tools/project.py").read_bytes() == b"# unrelated project tool\n"
    assert (target / "CLAUDE.md").read_bytes() == b"@AGENTS.md\nProject wrapper\n"
    assert not (target / "VENDOR.md").exists()
    assert (target / "dev/modules/onboarding/dev-tour.md").read_bytes() == b"New tour\n"
    assert (target / "dev/modules/onboarding/agent-team-onboarding.md").read_bytes() == b"Project onboarding\n"
    records = {row["dst"]: row for row in scaffold.read_lockfile(target)["files"]}
    assert records[NEW[1]]["hash"] == _digest(FORK)
    assert records[NEW[1]]["base_hash"] == _digest(LATEST[1])
    for key in ("layout_ancestry", "layout_base_commit", "layout_fork"):
        assert key not in records[NEW[1]]
    assert records["CLAUDE.md"]["hash"] == _digest(b"@AGENTS.md\nProject wrapper\n")


@pytest.mark.parametrize("problem", ("occupied", "linked", "directory", "unknown", "unproved",
                                     "non-hex", "outside-history", "blocked-trial"))
def test_layout_migration_refuses_or_reconciles(layout, capsys, problem):
    source, target, old_rev = layout
    destination = target / NEW[0]
    destination.parent.mkdir(parents=True)
    if problem == "occupied":
        destination.write_bytes(b"my board\n")
    elif problem == "linked":
        try:
            make_symlink(destination, target / "tools/project.py")
        except OSError as exc:
            pytest.skip(f"links unavailable: {exc}")
    elif problem == "directory":
        destination.mkdir()
    else:
        lock = scaffold.read_lockfile(target)
        if problem == "unproved":
            lock["files"][1]["base_hash"] = _digest(b"a different historical copy\n")
        elif problem == "outside-history":
            elsewhere = _git(source, "commit-tree", f"{old_rev}^{{tree}}", "-m", "Outside Cairn history")
            _git(source, "branch", "layout-side", elsewhere)
            lock["cairn_commit"] = elsewhere
        elif problem == "blocked-trial":
            lock["cairn_commit"] = _git(source, "rev-parse", "HEAD")
        else:
            lock["cairn_commit"] = "unknown\x1b[31m" if problem == "non-hex" else "unknown"
        _put(target, LOCK, json.dumps(lock).encode("utf-8"))
        _commit(target, "legacy lock with unknown provenance")
    before = (target / LOCK).read_bytes()
    stage = (("--stage", "--to", "HEAD") if problem in ("occupied", "linked", "directory", "unknown")
             else ("--stage",))
    assert _upgrade(layout, *stage) == 2
    assert not (target / RECEIPT).exists()
    assert (target / LOCK).read_bytes() == before
    assert (target / OLD[0]).read_bytes() == ORIGINAL[0]

    captured = capsys.readouterr()
    output = captured.out + captured.err
    reconcile = re.search(r"--stage --reconcile-layout (?:[0-9a-f]{40}|[0-9a-f]{64})$", output, re.MULTILINE)
    if problem == "unproved":
        assert reconcile is not None
        assert _upgrade(layout, *reconcile.group().split()) == 0
    elif problem == "unknown":
        assert _upgrade(layout, "--stage", "--reconcile-layout", old_rev) == 0
    else:
        assert reconcile is None
        assert all(ch == "\n" or ch.isprintable() for ch in output)
        if problem == "blocked-trial":
            assert lock["cairn_commit"][:8] in output
            assert f"templates/{lock['files'][0]['src']}" in output
        return

    apply_reconcile = _printed_layout_apply(capsys.readouterr().out)
    assert apply_reconcile
    assert _upgrade(layout, *apply_reconcile) == 0
    capsys.readouterr()
    records = {row["dst"]: row for row in scaffold.read_lockfile(target)["files"]}
    assert records[OLD[1]]["layout_ancestry"] == "unknown"
    assert records[OLD[1]]["layout_fork"] is True
    assert (target / OLD[1]).read_bytes() == FORK
    assert not destination.exists()
    assert _upgrade(layout, *stage) == 0
    if problem == "unproved":
        apply_move = _printed_layout_apply(capsys.readouterr().out)
        assert apply_move
        assert _upgrade(layout, *apply_move) == 2
        _git(target, "add", "--", LOCK)
        _git(target, "commit", "-m", "Record the reconciled layout")
        assert _upgrade(layout, *apply_move) == 0
        assert not any((target / path).exists() for path in OLD)
        assert (target / NEW[0]).read_bytes() == LATEST[0]
        assert (target / NEW[1]).read_bytes() == FORK


SETTINGS = ("prose_roots.txt", "portable_security_policy.json")
SETTINGS_MODULES = {"prose_roots.txt": "content-security",
                    "portable_security_policy.json": "portable-security-sweeps"}


@pytest.mark.parametrize("old_place", ("scripts", "dev/tools"))
def test_settings_files_move_to_dev_cairn_from_either_old_place(tmp_path, capsys, old_place):
    """A 0.7 adopter (scripts/) and a 0.9.1 or 0.10.1 adopter (dev/tools/) each
    keep an edit to a settings file when it moves to dev/.cairn/ in one hop."""
    source, target = tmp_path / "source", tmp_path / "target"
    for root in (source, target):
        root.mkdir()
        _git(root, "init", "-q")
    original = {name: f"# original {name}\n".encode() for name in SETTINGS}
    latest = {name: f"# latest {name}\n".encode() for name in SETTINGS}
    edited = {name: f"# edited {name}\n".encode() for name in SETTINGS}
    revisions = {}
    for label, place, contents in (("old", old_place, original), ("new", "dev/.cairn", latest)):
        modules = {}
        for name in SETTINGS:
            modules.setdefault(SETTINGS_MODULES[name], []).append(
                f"InstallSpec('team-gated/{name}', '{place}/{name}', verbatim=True)")
            _put(source, f"templates/modules/team-gated/{name}", contents[name])
        body = ", ".join(f"{k!r}: [{', '.join(v)}]" for k, v in modules.items())
        _put(source, "install/_scaffold/config.py", (
            "_CORE_MAPPINGS: tuple = ()\n_SKILLS_MAPPINGS: tuple = ()\n"
            f"_MODULE_MAPPINGS: dict = {{{body}}}\n").encode("utf-8"))
        revisions[label] = _commit(source, f"settings at {place}")
    lock = {"schema": 1, "cairn_commit": revisions["old"], "modules": sorted(set(SETTINGS_MODULES.values())),
            "profile": {"preset": "solo-greenfield"}, "files": []}
    for name in SETTINGS:
        _put(target, f"{old_place}/{name}", edited[name])
        lock["files"].append({"src": f"modules/team-gated/{name}", "dst": f"{old_place}/{name}",
                              "verbatim": True, "base_hash": _digest(original[name]),
                              "hash": _digest(edited[name])})
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "pre-move project")
    args = ("--cairn-root", str(source), "--target", str(target))
    assert scaffold.main(["upgrade", *args, "--stage", "--to", "HEAD"]) == 0
    digest = _receipt(capsys)
    assert scaffold.main(["upgrade", *args, "--apply", "--migration-receipt", digest,
                          "--to", "HEAD"]) == 0
    records = {row["dst"]: row for row in scaffold.read_lockfile(target)["files"]}
    for name in SETTINGS:
        assert (target / "dev/.cairn" / name).read_bytes() == edited[name]
        assert not (target / old_place / name).exists()
        assert records[f"dev/.cairn/{name}"]["hash"] == _digest(edited[name])
        assert f"{old_place}/{name}" not in records


RENAMED_TOOLS = (("portable-security-sweeps", "team-gated", "portable_security_sweeps"),
                 ("python-security", "team-gated", "security_audit"),
                 ("security-verification", "default-on", "security_verification"))


@pytest.mark.parametrize("old_place", ("scripts", "dev/tools"))
def test_security_tools_lose_the_run_prefix_from_either_old_place(tmp_path, capsys, old_place):
    """A 0.7 adopter (scripts/run_*.py) and a 0.9.1 or 0.10.1 adopter
    (dev/tools/run_*.py) each keep an edit to a security tool when it moves to
    dev/tools/<name>.py in one hop, and no copy stays at the old name."""
    source, target = tmp_path / "source", tmp_path / "target"
    for root in (source, target):
        root.mkdir()
        _git(root, "init", "-q")
    original = {n: f"# original {n}\n".encode() for _, _, n in RENAMED_TOOLS}
    latest = {n: f"# latest {n}\n".encode() for _, _, n in RENAMED_TOOLS}
    edited = {n: f"# edited {n}\n".encode() for _, _, n in RENAMED_TOOLS}
    revisions = {}
    for label in ("old", "new"):
        modules = {}
        for module, folder, name in RENAMED_TOOLS:
            old_file = f"templates/modules/{folder}/run_{name}.py"
            new_file = f"templates/modules/{folder}/{name}.py"
            file, place, contents = ((old_file, f"{old_place}/run_{name}.py", original)
                                     if label == "old" else (new_file, f"dev/tools/{name}.py", latest))
            (source / (new_file if label == "old" else old_file)).unlink(missing_ok=True)
            _put(source, file, contents[name])
            modules.setdefault(module, []).append(
                f"InstallSpec('{folder}/{Path(file).name}', '{place}', verbatim=True)")
        body = ", ".join(f"{k!r}: [{', '.join(v)}]" for k, v in modules.items())
        _put(source, "install/_scaffold/config.py", (
            "_CORE_MAPPINGS: tuple = ()\n_SKILLS_MAPPINGS: tuple = ()\n"
            f"_MODULE_MAPPINGS: dict = {{{body}}}\n").encode("utf-8"))
        revisions[label] = _commit(source, f"security tools, {label} names")
    lock = {"schema": 1, "cairn_commit": revisions["old"],
            "modules": sorted(m for m, _, _ in RENAMED_TOOLS),
            "profile": {"preset": "solo-greenfield"}, "files": []}
    for _, folder, name in RENAMED_TOOLS:
        path = f"{old_place}/run_{name}.py"
        _put(target, path, edited[name])
        lock["files"].append({"src": f"modules/{folder}/run_{name}.py", "dst": path,
                              "verbatim": True, "base_hash": _digest(original[name]),
                              "hash": _digest(edited[name])})
    _put(target, LOCK, json.dumps(lock).encode("utf-8"))
    _commit(target, "pre-rename project")
    args = ("--cairn-root", str(source), "--target", str(target))
    assert scaffold.main(["upgrade", *args, "--stage", "--to", "HEAD"]) == 0
    digest = _receipt(capsys)
    assert scaffold.main(["upgrade", *args, "--apply", "--migration-receipt", digest,
                          "--to", "HEAD"]) == 0
    records = {row["dst"]: row for row in scaffold.read_lockfile(target)["files"]}
    for _, _, name in RENAMED_TOOLS:
        assert (target / "dev/tools" / f"{name}.py").read_bytes() == edited[name]
        assert not (target / old_place / f"run_{name}.py").exists()
        assert records[f"dev/tools/{name}.py"]["hash"] == _digest(edited[name])
        assert f"{old_place}/run_{name}.py" not in records
