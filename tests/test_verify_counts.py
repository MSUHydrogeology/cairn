"""Exercise registered measurements through the installed prose command.

Guards:
- dev.tools.prose.main
- dev.tools._prose.counts.main
- dev.tools._prose.counts.Result
- dev.tools._prose.counts.parse_annotations
- dev.tools._prose.counts.verify_text
- dev.tools._prose.measurements.Invariant
- dev.tools._prose.measurements.Snapshot
- dev.tools._prose.measurements.count_lines
- dev.tools._prose.measurements.count_files
- dev.tools._prose.measurements.count_defs
- dev.tools._prose.measurements.git_commits_in_range
- dev.tools._prose.measurements.load_registry
- dev.tools._prose.measurements.measure
- templates/modules/team-gated/prose.py::main
- templates/modules/team-gated/_prose/counts.py::main
- templates/modules/team-gated/_prose/counts.py::Result
- templates/modules/team-gated/_prose/counts.py::parse_annotations
- templates/modules/team-gated/_prose/counts.py::verify_text
- templates/modules/team-gated/_prose/measurements.py::Invariant
- templates/modules/team-gated/_prose/measurements.py::Snapshot
- templates/modules/team-gated/_prose/measurements.py::count_lines
- templates/modules/team-gated/_prose/measurements.py::count_files
- templates/modules/team-gated/_prose/measurements.py::count_defs
- templates/modules/team-gated/_prose/measurements.py::git_commits_in_range
- templates/modules/team-gated/_prose/measurements.py::load_registry
- templates/modules/team-gated/_prose/measurements.py::measure
- dev.tools._git_read.reads.run_git
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))


def _seed_binding_repo(root: Path) -> None:
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Cairn binding test",
        "GIT_AUTHOR_EMAIL": "binding-test@example.invalid",
        "GIT_COMMITTER_NAME": "Cairn binding test",
        "GIT_COMMITTER_EMAIL": "binding-test@example.invalid",
    })
    subprocess.run(["git", "-C", str(root), "init", "-q"], env=env,
                   check=True, capture_output=True)
    sample = root / "binding-seed.txt"
    sample.write_text("first\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "binding-seed.txt"],
                   env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "first"],
                   env=env, check=True, capture_output=True)
    sample.write_text("second\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "binding-seed.txt"],
                   env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "second"],
                   env=env, check=True, capture_output=True)


def test_installed_measurement_commands(tmp_path: Path):
    """Installed commands enforce the registry and measurement promises."""
    from install.scaffold import main as scaffold_main

    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Measurements\ntest_command: pytest\nmodules:\n"
                       "  - claim-check\n  - doc-drift-prevention\n")
    assert scaffold_main(["--config", str(profile), "--target", str(project),
                          "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    registry = project / "dev/.cairn/measurements.json"
    document = project / "claims.md"
    verifier = project / "dev/tools/prose.py"

    def run(command="counts", *args):
        return subprocess.run([sys.executable, str(verifier), command, *map(str, args or (document,))], cwd=project,
                              text=True, capture_output=True)

    document.write_text("No claims.\n")
    assert "0 ok" in run().stdout
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "claims.md"}}))
    document.write_text("9 samples in 1 line <!-- verify: lines -->\n")
    assert run().returncode == 0
    document.write_text("2 <!-- verify: lines -->\n")
    assert run().returncode == 1
    both = run("counts", project / "unknown.md", document)
    assert both.returncode == 2
    assert "unknown.md" in both.stderr and "DRIFT" in both.stderr
    for marker in ("2 <!-- verify: docs.files -->", "<!-- verify: lines", "<!-- verify: lines -->", "1 <!--\nverify: lines -->"):
        document.write_text(marker)
        assert run().returncode == 1
    document.write_text("1 <!-- verify : lines -->\n")
    assert run().returncode == 1
    assert run("check").returncode == 1
    document.write_text("1 <!-- verify: lines -->\n")
    registry.write_text(json.dumps({"bad.key": {"kind": "snapshot", "value": 1, "as_of": "2026-01-01"}}))
    assert run().returncode == 1
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "x", "root": "absent"}}))
    assert run().returncode == 3
    skipped = run("check")
    assert skipped.returncode == 3 and "SKIPPED" in skipped.stdout, skipped.stdout + skipped.stderr
    document.write_text("1 <!-- verify: lines -->\n[Broken link](absent.md)\n")
    failed = run("check")
    assert failed.returncode == 1 and "SKIPPED" in failed.stdout, failed.stdout + failed.stderr
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "../outside"}}))
    assert run().returncode == 1
    registry.write_text("{}")
    document.write_text("1 <!-- verify: unknown -->\n")
    assert run().returncode == 1
    registry.write_text('{"item":{},"item":{}}')
    assert run().returncode == 1
    document.write_text("No markers.\n")
    registry.unlink()
    assert run().returncode == 1
    assert run("check").returncode == 0
    document.write_text("1 <!-- verify: unknown -->\n")
    assert run("check").returncode != 0
    support = verifier.parent / "_prose/measurements.py"
    support.unlink()
    missing = run("check")
    assert missing.returncode == 2 and "measurements.py" in missing.stderr
    document.write_text("2 <!-- verify-preset: solo-greenfield -->\n"
                        "<!-- verification note -->\n<!-- Remember to verify the notes. -->\n")
    assert run("check").returncode == 0
    # Restore the installed helper before the remaining registry refusals.
    support.write_bytes((CAIRN_ROOT / "templates/modules/team-gated/_prose/measurements.py").read_bytes())
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    make_symlink(registry, outside)
    assert run().returncode == 1
    registry.unlink()
    registry.write_text("{")
    assert run().returncode == 1
    registry.unlink()
    registry.mkdir()
    assert run().returncode == 1
    registry.rmdir()
    registry.write_text("{}")
    registry.chmod(0)
    try:
        if not os.access(registry, os.R_OK):
            assert run().returncode == 1
    finally:
        registry.chmod(0o600)


def test_installed_measurement_security_and_history(tmp_path: Path):
    from install.scaffold import main as scaffold_main

    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Measurements\ntest_command: pytest\nmodules:\n  - claim-check\n")
    assert scaffold_main(["--config", str(profile), "--target", str(project),
                          "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    _seed_binding_repo(project)
    registry = project / "dev/.cairn/measurements.json"
    document = project / "claims.md"
    verifier = project / "dev/tools/prose.py"

    def check(entry, claim="1 <!-- verify: item -->\n"):
        registry.write_text(json.dumps({"item": entry}))
        document.write_text(claim)
        return subprocess.run([sys.executable, str(verifier), "counts", str(document)],
                              cwd=project, text=True, capture_output=True)

    def invariant(fn, target, **extra):
        return {"kind": "invariant", "fn": fn, "target": target, **extra}

    assert check({"kind": "snapshot", "value": 5, "as_of": "2026-01-01"},
                 "as of 2026-01-01: 5 <!-- verify: item -->\n").returncode == 0
    assert check({"kind": "snapshot", "value": 5, "as_of": "2026-01-01"},
                 "5 <!-- verify: item -->\n").returncode == 1
    source = project / "sample.py"
    source.write_text("def f():\n    pass\n")
    assert check(invariant("count_defs", "sample.py")).returncode == 0
    folder = project / "folder"
    folder.mkdir()
    (folder / "one").write_text("x")
    (folder / ".ignored").write_text("x")
    assert check(invariant("count_files", "folder")).returncode == 0
    if os.name != "nt":
        locked = folder / "unreadable"
        locked.mkdir()
        locked.chmod(0)
        try:
            if not os.access(locked, os.R_OK):
                assert check(invariant("count_files", "folder")).returncode == 1
        finally:
            locked.chmod(0o700)
    (tmp_path / "outside").touch()
    make_symlink(folder / "escape", tmp_path / "outside")
    assert check(invariant("count_files", "folder")).returncode == 1
    make_symlink(project / "outside-link", tmp_path / "outside")
    assert check(invariant("count_lines", "outside-link")).returncode == 1
    assert check(invariant("count_lines", "x", root="../absent")).returncode == 1
    assert check(invariant("git_commits_in_range", "HEAD~1..HEAD")).returncode == 0
    assert check(invariant("git_commits_in_range", "--HEAD..HEAD")).returncode == 1
    (project / "missing-left..missing-right").write_text("x")
    assert check(invariant("git_commits_in_range", "missing-left..missing-right")).returncode == 1
    assert check(invariant("git_commits_in_range", "HEAD~1..HEAD", root="folder")).returncode == 1
