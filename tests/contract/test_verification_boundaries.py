"""The quality gate defaults to integrity and both static checks.

Guards:
- dev.release.quality_check.main
- dev.tools.quality_check.run_gates
"""
from dev.tools import quality_check


def test_quality_check_cli_default_selects_every_leg(tmp_path, capsys, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    release = tmp_path / "dev/release"
    release.mkdir(parents=True)
    (release / "unused.py").write_text("def unused(): pass\n")

    document = docs / "intro.md"
    document.write_text("Claude [missing](absent.md)\n", encoding="utf-8")
    links = quality_check._package.documents.load_prose("links")
    monkeypatch.setattr(quality_check, "check_layout", lambda root: [])
    monkeypatch.setattr(links.tracked, "tracked_markdown", lambda root: [document])
    monkeypatch.setattr(links.tracked, "tracked_index_paths", lambda root: ["docs/intro.md"])
    monkeypatch.setattr(links.git_reader, "run_git", lambda *args: _EmptyGit())
    assert quality_check.main(["--root", str(tmp_path), "--report"]) == 1
    rows = capsys.readouterr().out.splitlines()
    assert {row.split("\t", 1)[0] for row in rows} == {"integrity", "neutrality", "redundancy"}



class _EmptyGit:
    state = "completed"
    returncode = 0
    stdout = b""
