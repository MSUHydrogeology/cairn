"""The quality gate defaults to both static checks.

Guards:
- dev.release.quality_gate.main
- dev.release.quality_gate.run_gates
- dev.release.quality_gate._SUB_GATES
- dev.release.quality_gate._print_report
"""
from dev.release import quality_gate


def test_quality_gate_cli_default_still_selects_every_leg(tmp_path, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "intro.md").write_text("Claude")
    release = tmp_path / "dev/release"
    release.mkdir(parents=True)
    (release / "unused.py").write_text("def unused(): pass\n")

    assert quality_gate.main(["--root", str(tmp_path), "--report"]) == 1
    rows = capsys.readouterr().out.splitlines()
    assert {row.split("\t", 1)[0] for row in rows} == {"neutrality", "redundancy"}

