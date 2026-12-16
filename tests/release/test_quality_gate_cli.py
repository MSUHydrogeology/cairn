"""The command preserves one machine-readable row per finding.

Guards:
- dev.release.quality_gate.main
- dev.release.quality_gate._print_report
- dev.release.quality_gate.Finding
- dev.release.quality_gate.GateReport
"""
from dev.release import quality_gate as qg


def test_report_flattens_multiline_failure_message(monkeypatch, tmp_path, capsys):
    finding = qg.Finding("neutrality", "fail", "docs/a.md", 2, "first\nsecond")
    monkeypatch.setattr(qg, "run_gates", lambda *_: qg.GateReport([finding]))

    assert qg.main(["--root", str(tmp_path), "--report"]) == 1
    rows = capsys.readouterr().out.splitlines()
    assert len(rows) == 1
    assert rows[0].split("\t") == [
        finding.sub_gate, finding.severity, finding.file, str(finding.line),
        finding.message.replace("\n", "\\n"),
    ]
