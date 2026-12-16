"""The command preserves one machine-readable row per finding.

Guards:
- dev.release.quality_check.main
- dev.tools._quality_check.report.Finding
- dev.tools._quality_check.report.GateReport
"""
from dev.tools import quality_check as qg


def test_report_flattens_multiline_failure_message(monkeypatch, tmp_path, capsys):
    finding = qg.Finding("neutrality", "fail", "docs/a.md", 2, "first\nsecond")
    monkeypatch.setattr(qg, "run_gates", lambda *_, **__: qg.GateReport([finding]))

    assert qg.main(["--root", str(tmp_path), "--report"]) == 1
    rows = capsys.readouterr().out.splitlines()
    assert len(rows) == 1
    assert rows[0].split("\t") == [
        finding.sub_gate, finding.severity, finding.file, str(finding.line),
        finding.message.replace("\n", "\\n"),
    ]
