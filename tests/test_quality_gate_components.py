"""Focused quality-gate command contracts on built fixture trees.

Guards:
- tests.quality_gate.main
- tests.quality_gate.run_gates
- tests.quality_gate._build_arg_parser
- tests.quality_gate._resolve_seeds
- tests.quality_gate._print_report
- tests.quality_gate._run_neutrality
- tests.quality_gate._walk_neutrality_files
- tests.quality_gate._scan_neutrality_file
- tests.quality_gate._is_directive_only_line
- tests.quality_gate._NEUTRALITY_FILE_SUFFIXES
- tests.quality_gate._VENDOR_DENYLIST
- tests.quality_gate._PROJECT_DENYLIST
- tests.quality_gate._ALL_NEUTRALITY_TOKENS
- tests.quality_gate._VENDOR_OK_BEGIN_RE
- tests.quality_gate._VENDOR_OK_END_RE
- tests.quality_gate._VENDOR_OK_LINE_RE
- tests.quality_gate._CASE_STUDY_RE
- tests.quality_gate._ANY_DIRECTIVE_RE
- tests.quality_gate.Finding
- tests.quality_gate.GateReport
- tests.quality_gate._SUB_GATES
- tests.quality_gate._NEUTRALITY_SCAN_ROOTS
- tests.quality_gate._DEFAULT_SHINGLE_SIZE
- tests.quality_gate._DEFAULT_JACCARD_THRESHOLD
- tests.quality_gate._R1_SCAN_ROOTS
- tests.quality_gate._R6_SCAN_ROOTS
- tests.quality_gate._R6_EXCLUDE_DIRS
- tests.quality_gate._word_shingles
- tests.quality_gate._jaccard
- tests.quality_gate._run_r1_redundancy
- tests.quality_gate._collect_py_defs_and_refs
- tests.quality_gate._run_r6_redundancy
- tests.quality_gate._run_redundancy
- tests/quality_gate_unused_def_whitelist.py

Whole-file guard reasons:
tests/quality_gate_unused_def_whitelist.py — the command loads the real whitelist and must omit the listed unused name while reporting the unrelated unused definition.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
QG_SRC = CAIRN_ROOT / "tests" / "quality_gate.py"

pytestmark = pytest.mark.skipif(
    not QG_SRC.exists(), reason="quality_gate.py not available",
)


def _load_qg(name: str = "_quality_gate_components_under_test") -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, QG_SRC)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def qg() -> ModuleType:
    return _load_qg()


class TestExitCodes:
    def test_bad_root_exits_2(self, qg, tmp_path, capsys):
        not_a_dir = tmp_path / "nope"
        rc = qg.main(["--root", str(not_a_dir), "--sub", "neutrality"])
        assert rc == 2

    def test_clean_neutrality_subset_exits_0(self, qg, tmp_path, capsys):
        # An empty repo under the seven scan roots: zero findings -> 0.
        (tmp_path / "docs" / "methodology").mkdir(parents=True)
        (tmp_path / "docs" / "methodology" / "ok.md").write_text(
            "# Clean prose with no vendor or project tokens.\n"
        )
        rc = qg.main([
            "--root", str(tmp_path), "--sub", "neutrality",
        ])
        assert rc == 0
        out = capsys.readouterr().out
        # Per-sub-gate header always prints for sub-gates that ran,
        # even when zero findings -- so the user sees the gate
        # confirmed its scan, not silently skipped.
        assert "[neutrality]" in out
        assert "fail=0" in out
        assert "(no findings)" in out
        assert "[order-independence]" not in out
        assert "[redundancy]" not in out

    def test_neutrality_failure_exits_1(self, qg, tmp_path, capsys):
        (tmp_path / "docs" / "methodology").mkdir(parents=True)
        (tmp_path / "docs" / "methodology" / "leak.md").write_text(
            "# Some text mentioning Claude without exemption.\n"
        )
        rc = qg.main([
            "--root", str(tmp_path), "--sub", "neutrality",
        ])
        assert rc == 1


class TestReport:
    def test_machine_report_is_tab_separated(self, qg, tmp_path, capsys):
        (tmp_path / "docs" / "methodology").mkdir(parents=True)
        (tmp_path / "docs" / "methodology" / "leak.md").write_text(
            "Mention of Claude here.\n"
        )
        qg.main([
            "--root", str(tmp_path), "--sub", "neutrality", "--report",
        ])
        out = capsys.readouterr().out
        # Find the fail line; verify it has 4 tabs (5 fields).
        for line in out.splitlines():
            if line.startswith("neutrality\t"):
                fields = line.split("\t")
                assert len(fields) == 5, fields
                assert fields[1] == "fail"
                return
        pytest.fail("no neutrality fail finding in --report output")


class TestSubSelection:
    def test_sub_neutrality_only_runs_neutrality(self, qg, tmp_path, capsys):
        (tmp_path / "docs" / "methodology").mkdir(parents=True)
        (tmp_path / "docs" / "methodology" / "ok.md").write_text("clean prose\n")
        qg.main([
            "--root", str(tmp_path), "--sub", "neutrality",
        ])
        out = capsys.readouterr().out
        assert "[neutrality]" in out
        assert "[redundancy]" not in out
        assert "[order-independence]" not in out

    def test_sub_repeatable(self, qg, tmp_path, capsys):
        (tmp_path / "docs" / "methodology").mkdir(parents=True)
        (tmp_path / "docs" / "methodology" / "ok.md").write_text("clean prose\n")
        qg.main([
            "--root", str(tmp_path),
            "--sub", "neutrality", "--sub", "redundancy",
        ])
        out = capsys.readouterr().out
        assert "[neutrality]" in out
        assert "[redundancy]" in out
        assert "[order-independence]" not in out


class _Report(NamedTuple):
    returncode: int
    stdout: str
    stderr: str


def _public_report(qg, capsys, root: Path, *options: str) -> _Report:
    status = qg.main([
        "--root", str(root), "--sub", "redundancy", "--report", *options,
    ])
    captured = capsys.readouterr()
    return _Report(status, captured.out, captured.err)


def _report_rows(result: _Report) -> list[str]:
    return [line for line in result.stdout.splitlines() if line]


class TestR1Shingles:
    def test_cli_threshold_changes_report(self, qg, tmp_path, capsys):
        common = (
            "alpha beta gamma delta epsilon zeta eta theta iota kappa "
            "one two three four five six seven eight nine ten "
            "eleven twelve thirteen fourteen fifteen sixteen"
        )
        docs = tmp_path / "docs" / "methodology"
        docs.mkdir(parents=True)
        (docs / "a.md").write_text(common + " Xa Xb Xc")
        (docs / "b.md").write_text(common + " Yp Yq Yr")

        low = _public_report(qg, capsys, tmp_path, "--jaccard-threshold", "0.40")
        high = _public_report(qg, capsys, tmp_path, "--jaccard-threshold", "0.99")
        assert low.returncode == high.returncode == 0
        assert any("R1 overlap" in row for row in _report_rows(low)), low.stdout
        assert not any("R1 overlap" in row for row in _report_rows(high)), high.stdout

        default_passage = (
            "The quick brown fox jumps over the lazy dog and "
            "the rain in Spain stays mainly on the plain.\n"
        )
        (docs / "a.md").write_text(default_passage)
        (docs / "b.md").write_text(default_passage)
        default = _public_report(qg, capsys, tmp_path)
        assert default.returncode == 0, default.stderr
        assert any("R1 overlap" in row for row in _report_rows(default)), default.stdout

    def test_cli_shingle_size_changes_report(self, qg, tmp_path, capsys):
        docs = tmp_path / "docs" / "methodology"
        docs.mkdir(parents=True)
        (docs / "a.md").write_text("alpha beta gamma delta epsilon\n")
        (docs / "b.md").write_text(
            "alpha beta gamma delta epsilon other words different stuff\n"
        )

        short = _public_report(
            qg, capsys, tmp_path, "--shingle-size", "5", "--jaccard-threshold", "0.10",
        )
        long = _public_report(
            qg, capsys, tmp_path, "--shingle-size", "10", "--jaccard-threshold", "0.10",
        )
        assert short.returncode == long.returncode == 0
        assert any("R1 overlap" in row for row in _report_rows(short)), short.stdout
        assert not any("R1 overlap" in row for row in _report_rows(long)), long.stdout


class TestR6UnusedDef:
    def test_cli_counts_cross_file_helper_reference(self, qg, tmp_path, capsys):
        release = tmp_path / "dev/release"
        release.mkdir(parents=True)
        (release / "a_consumer.py").write_text(
            "import x\n\n\ndef consume():\n    return x.helper()\n"
        )
        (release / "z_provider.py").write_text(
            "def helper():\n    return 1\n\n"
            "def _cmd_claim(args):\n    print('claimed:' + args[0])\n\n"
            "def unrelated_unused():\n    return 2\n"
        )

        report = _public_report(qg, capsys, tmp_path)
        rows = _report_rows(report)
        assert report.returncode == 1, report.stdout
        assert not any("R6 def `helper`" in row for row in rows), report.stdout
        assert not any("R6 def `_cmd_claim`" in row for row in rows), report.stdout
        assert any(
            "R6 def `unrelated_unused`" in row for row in rows
        ), report.stdout


# The names and file types the gate must read, written out here and not read
# back from the checker: a name or type dropped from the checker's own list
# would otherwise leave every test green and the gate reading zero, because
# nothing in the tree uses it any more.
_LISTED_NAMES = (
    "Claude", "Codex", "Anthropic", "OpenAI", "Google", "DeepMind",
    "Microsoft", "Gemini", "GPT", "Llama", "LLaMA", "Antigravity",
    "Cursor", "Copilot", "Windsurf", "Cline", "OpenCode",
    "modflow_tools", "LHM",
)
_TEMPLATE_FILE_TYPES = (".md", ".yml", ".yaml", ".py", ".m", ".R", ".jl", ".js", ".java",
                        ".c", ".h", ".f90", ".toml", ".json", ".txt")


_EACH_FILE_ONCE = "every file written fails once, on line 1"


_MD = "docs/methodology/"
_TM = "templates/modules/x.md"

# One row per verdict the gate gives.  ``files`` maps a path under the repo
# root to its text.
# ``fails`` lists the (path, line) of every failing finding, once per finding.
# ``printed`` lists the exemption reasons the report must echo for audit.
_VERDICTS = [
    pytest.param(
        {_MD + "leak.md": "Built first in modflow_tools, then ported.\n"},
        [(_MD + "leak.md", 1)], [], id="project-name-in-docs-fails"),
    pytest.param(
        {"bootstrap/tests/test_x.py": "# Ported from modflow_tools' test.\n"
                                      "# Reviewed by Codex.\n"},
        [], [], id="py-outside-templates-is-not-scanned"),
    pytest.param(
        {_MD + "ok.md": "The Claude assistant "
                        "<!-- vendor-ok: case study sentence -->\n"},
        [], ["case study sentence"], id="same-line-directive-exempts"),
    pytest.param(
        {_MD + "ok.md": "<!-- vendor-ok: documented reason -->\n"
                        "The Claude reference here is exempt.\n"},
        [], ["documented reason"], id="directive-above-exempts-next-line"),
    pytest.param(
        {_MD + "leak.md": "<!-- vendor-ok: only the next line -->\n"
                          "Claude exempted by directive above.\n"
                          "Claude on this line is NOT exempted.\n"},
        [(_MD + "leak.md", 3)], ["only the next line"],
        id="line-directive-does-not-bleed"),
    pytest.param(
        {_MD + "bad.md": "<!-- vendor-ok: -->\nClaude here.\n"},
        [(_MD + "bad.md", 1)], [], id="line-directive-needs-a-reason"),
    pytest.param(
        {_MD + "ok.md": "<!-- vendor-ok-begin: section quotes a vendor doc -->\n"
                        "Claude said X.  Codex said Y.\n"
                        "<!-- vendor-ok-end -->\n"
                        "Outside the block: Claude here is NOT exempted.\n"},
        [(_MD + "ok.md", 4)], ["section quotes a vendor doc"],
        id="block-exempts-only-inside"),
    pytest.param(
        {_MD + "orphan.md": "<!-- vendor-ok-begin: forgot to close -->\n"
                            "Claude here.\n"
                            "End of file with no vendor-ok-end.\n"},
        [(_MD + "orphan.md", 1)], [], id="block-begin-without-end-fails"),
    pytest.param(
        {_MD + "orphan.md": "Some prose.\n<!-- vendor-ok-end -->\n"
                            "More prose.\n"},
        [(_MD + "orphan.md", 2)], [], id="block-end-without-begin-fails"),
    pytest.param(
        {_MD + "bad.md": "<!-- vendor-ok-begin: -->\nClaude.\n"
                         "<!-- vendor-ok-end -->\n"},
        [(_MD + "bad.md", 1)], [], id="block-directive-needs-a-reason"),
    pytest.param(
        {"case-studies/modflow_tools.md": "<!-- case-study -->\n"
                                          "# modflow_tools as the reference.\n\n"
                                          "Built with Claude and Codex.\n"},
        [], [], id="case-study-marker-in-case-studies-exempts"),
    pytest.param(
        {_MD + "leak.md": "<!-- case-study -->\n"
                          "Claude here would be exempt if the marker held.\n"},
        [(_MD + "leak.md", 1), (_MD + "leak.md", 2)],
        [], id="case-study-marker-elsewhere-fails-and-exempts-nothing"),
    pytest.param(
        {"templates/modules/team-gated/x.md": "<!-- vendor-ok: docs example -->\n"
                                              "Adopter docs.\n"},
        [("templates/modules/team-gated/x.md", 1)], [],
        id="vendor-ok-directive-in-templates-fails"),
    pytest.param(
        {_TM: "<!-- case-study -->\nTemplated case study.\n"},
        [(_TM, 1)], [], id="case-study-marker-in-templates-fails"),
    pytest.param(
        {_TM: "# Clean template content\n\nNo directives, no names.\n"},
        [], [], id="clean-template-passes"),
    pytest.param(
        {"templates/core/AGENTS.md": "Claude should not ship in a template.\n"},
        [("templates/core/AGENTS.md", 1)], [],
        id="vendor-name-in-template-fails-without-a-directive"),
    pytest.param(
        {"templates/modules/leak.md": "Borrowed from modflow_tools' module.\n"},
        [("templates/modules/leak.md", 1)], [],
        id="project-name-in-template-fails-without-a-directive"),
    pytest.param(
        {_TM: "# A template\n<!-- reviewed by Claude -->\n"},
        [(_TM, 2)], [], id="name-in-a-template-html-comment-fails"),
    pytest.param(
        {_TM: "<!-- vendor-ok: Claude example -->\n"},
        [(_TM, 1), (_TM, 1)], [],
        id="template-directive-that-names-a-vendor-fails-twice"),
    pytest.param(
        {_MD + "howto.md": "# Syntax\n\n"
                           "Wrap a block in `<!-- vendor-ok-begin: ... -->` "
                           "and `<!-- vendor-ok-end -->` -- shown in backticks\n"
                           "so the gate does not treat it as live.\n",
         "docs/howto.md": "# Syntax\n\nA `<!-- case-study -->` marker at the "
                          "file head exempts the whole file.\n"},
        [], [], id="directives-shown-in-backticks-are-not-live"),
    pytest.param(
        {_MD + "ok.md": "<!-- vendor-ok: cite of a real review -->\n"
                        "Codex's pre-cut review was sharp.\n"},
        [], ["cite of a real review"], id="exemption-reason-is-printed"),
    pytest.param(
        {_TM: "Metadata about a Clinelike, Googled, GPTs-free thing.\n"},
        [], [], id="a-name-inside-a-longer-word-is-not-a-hit"),
    pytest.param(
        {_TM: "".join(f"Works with {name} too.\n" for name in _LISTED_NAMES)},
        [(_TM, line) for line in range(1, len(_LISTED_NAMES) + 1)], [],
        id="every-listed-name-is-read"),
    pytest.param(
        {f"templates/core/x{suffix}": "Written with Claude.\n"
         for suffix in _TEMPLATE_FILE_TYPES},
        _EACH_FILE_ONCE, [], id="every-listed-file-type-is-read-in-templates"),
]


@pytest.mark.parametrize("files, fails, printed", _VERDICTS)
def test_neutrality_gate_verdicts_through_its_cli(
    qg, tmp_path, capsys, files, fails, printed,
):
    """Names fail, exemptions are scoped and need a reason, and templates
    refuse every exemption.  Judged by the exit status, the failing
    (path, line) pairs and the exemption reasons the report echoes."""
    if fails == _EACH_FILE_ONCE:
        fails = [(path, 1) for path in files]
    for rel, text in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    code = qg.main(
        ["--sub", "neutrality", "--report", "--root", str(tmp_path)])
    rows = [line.split("\t", 4) for line in capsys.readouterr().out.splitlines()]
    failed = sorted((row[2], int(row[3])) for row in rows if row[1] == "fail")
    echoed = [reason for reason in printed
              if any(reason in row[4] for row in rows if row[1] == "info")]
    assert (code, failed, echoed) == (1 if fails else 0, sorted(fails), printed)
