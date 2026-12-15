"""Release membership decisions from built report and native-mark fixtures.

Guards:
- dev.release.check_release_test_members.CheckError
- dev.release.check_release_test_members.main
- dev.release.check_release_test_members.native_host
- dev.release.check_release_test_members.native_marks
- dev.release.check_release_test_members.unmatched
- dev/tools/_test_graph/languages/python/marks.py::read_native_marks
- dev/tools/_test_graph/core/release.py::native_host
- dev/tools/_test_graph/core/release.py::unmatched
- dev/tools/_test_graph/core/release.py::NativeMarkError
- dev.release.check_release_test_members._refuse_unless_listed
- dev.release.check_release_test_members._report
- dev.release.check_release_test_members._report_file
- dev.release.check_release_test_members.compare
- dev.release.check_release_test_members.required_files

"""
from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import NamedTuple
import xml.etree.ElementTree as ET

import pytest

from dev.release import check_release_test_members as checker
from tests._windows_programs import make_symlink

VICTIM = "tests/test_security_lint.py"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "tests").mkdir()
    for relative in (VICTIM, "tests/test_security_marker.py"):
        (tmp_path / relative).write_text(
            "def test_pass():\n    assert True\n", encoding="utf-8",
        )
    (tmp_path / "required.json").write_text(json.dumps([VICTIM]))
    return tmp_path


class _Comparison(NamedTuple):
    returncode: int
    stdout: str
    stderr: str


@pytest.fixture
def check(capsys):
    def run(root: Path, report: Path, start: int) -> _Comparison:
        status = checker.main([
            str(report), "--started-ns", str(start), "--root", str(root),
            "--required-files", str(root / "required.json"),
        ])
        captured = capsys.readouterr()
        return _Comparison(status, captured.out, captured.err)

    return run


def _xml(*, classname: str = "tests.test_security_lint",
         name: str = "test_ok", outcome: str | None = None) -> ET.Element:
    suite = ET.Element("testsuite", tests="1", failures="0", errors="0", skipped="0")
    case = ET.SubElement(suite, "testcase", classname=classname, name=name)
    if outcome:
        ET.SubElement(case, outcome)
        suite.set({"failure": "failures", "error": "errors", "skipped": "skipped"}[outcome], "1")
    return suite


@pytest.fixture
def evidence(project: Path):
    report = project / "report.xml"
    ET.ElementTree(_xml()).write(report, encoding="utf-8")
    # The checker refuses a report older than the run's start. A file system stamps a
    # file from a coarse clock that can read earlier than time.time_ns() (always on
    # Linux, often on Windows), so take the start from the report's own time: a test
    # that rewrites the report then never makes it look older than the start.
    start = report.stat().st_mtime_ns
    return project, report, start


def test_minimal_report_passes(evidence, check):
    root, report, start = evidence
    assert check(root, report, start).returncode == 0


@pytest.mark.parametrize("fault,reason", [
    ("absent", "report is absent or malformed"),
    ("stale", "report is stale or has a future modification time"),
    ("future", "report is stale or has a future modification time"),
    ("malformed", "report is absent or malformed"),
    ("dtd", "report contains unsupported XML declarations"),
    ("utf16", "report is absent or malformed"),
    ("symlink", "report must be a regular, non-symlink file"),
    ("oversized", "report exceeds the size limit"),
    ("empty", "required files without successful executed cases"),
    ("counts", "suite counts are absent or disagree"),
    ("duplicate", "ambiguous or duplicate test identity"),
    ("two-suites", "report must describe exactly one pytest suite"),
    ("unknown-class", "test classname does not resolve to exactly one source file"),
    ("ambiguous-class", "test classname does not resolve to exactly one source file"),
    ("file-disagrees", "test file and classname identities disagree"),
    ("missing-name", "ambiguous or duplicate test identity"),
    ("nested-case", "test case has ambiguous outcomes"),
    ("two-outcomes", "test case has ambiguous outcomes"),
    ("no-success", "required files without successful executed cases"),
    ("skipped", "a required file has a skipped case"),
    ("failure", "a required file has a failed case"),
    ("error", "a required file has a failed case"),
    ("missing-source", "test file is missing or outside the project"),
])
def test_report_refusals(evidence, check, fault: str, reason: str):
    root, report, start = evidence
    suite = _xml()
    case = suite.find("testcase")
    assert case is not None
    if fault == "absent":
        report.unlink()
    elif fault in {"stale", "future"}:
        stamp = start - 1 if fault == "stale" else time.time_ns() + 10**12
        os.utime(report, ns=(stamp, stamp))
    elif fault == "malformed":
        report.write_text("<broken")
    elif fault == "dtd":
        report.write_text('<!DOCTYPE x [<!ENTITY x "boom">]><testsuite/>')
    elif fault == "utf16":
        report.write_bytes(ET.tostring(suite, encoding="utf-16"))
    elif fault == "symlink":
        target = report.with_name("target.xml")
        report.rename(target)
        make_symlink(report, target)
    elif fault == "oversized":
        with report.open("wb") as handle:
            handle.truncate(32 * 1024 * 1024 + 1)
    elif fault == "missing-source":
        (root / VICTIM).unlink()
    else:
        if fault == "empty":
            suite.remove(case)
            suite.set("tests", "0")
        elif fault == "counts":
            suite.set("tests", "9")
        elif fault == "duplicate":
            suite.append(ET.fromstring(ET.tostring(case)))
            suite.set("tests", "2")
        elif fault == "two-suites":
            container = ET.Element("testsuites")
            container.extend([suite, ET.fromstring(ET.tostring(suite))])
            suite = container
        elif fault == "unknown-class":
            case.set("classname", "not.a.source.file")
        elif fault == "ambiguous-class":
            (root / "tests.test_security_lint.py").write_text("")
        elif fault == "file-disagrees":
            case.set("file", "tests/test_security_marker.py")
        elif fault == "missing-name":
            case.attrib.pop("name")
        elif fault == "nested-case":
            ET.SubElement(case, "testcase")
        elif fault == "two-outcomes":
            ET.SubElement(case, "skipped")
            ET.SubElement(case, "failure")
        elif fault == "no-success":
            case.set("classname", "tests.test_security_marker")
        else:
            suite = _xml(outcome=fault)
        ET.ElementTree(suite).write(report, encoding="utf-8")
    result = check(root, report, start)
    assert result.returncode != 0, fault
    assert reason in result.stderr, result.stderr
    if fault == "stale":
        assert "passed" not in result.stdout
        empty = root / "pytest.xml"
        empty.touch(exist_ok=False)
        result = check(root, empty, empty.stat().st_mtime_ns + 1)
        assert result.returncode != 0
        assert "passed" not in result.stdout
    elif fault == "file-disagrees":
        assert result.returncode == 1, result.stderr
        if os.name == "nt":
            case.set("file", r"tests\test_security_marker.py")
            ET.ElementTree(suite).write(report, encoding="utf-8")
            result = check(root, report, start)
            assert result.returncode == 1, result.stderr
            assert reason in result.stderr, result.stderr


@pytest.mark.parametrize("file_identity", [
    "//example.invalid/share/test_sample.py",
    r"\\example.invalid\share\test_sample.py",
])
def test_report_rejects_unc_file_identity(evidence, check, file_identity):
    root, report, start = evidence
    assert check(root, report, start).returncode == 0
    suite = _xml()
    suite.find("testcase").set("file", file_identity)
    ET.ElementTree(suite).write(report, encoding="utf-8")
    submitted = report.read_bytes()
    result = check(root, report, start)
    assert result.returncode == 1 and result.stdout == ""
    assert file_identity not in result.stderr
    assert report.read_bytes() == submitted


@pytest.mark.skipif(os.name == "nt",
                    reason="on Windows the backslash spelling is accepted; the next test covers it")
def test_backslash_file_field_is_refused_off_windows(evidence, check):
    root, report, start = evidence
    assert check(root, report, start).returncode == 0
    suite = _xml()
    suite[0].set("file", "tests\\test_security_lint.py")
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = check(root, report, start)
    assert result.returncode == 1, result.stderr
    assert result.stdout == ""


@pytest.mark.skipif(os.name != "nt",
                    reason="pytest writes a backslash file= path only on Windows")
def test_backslash_file_field_is_accepted_on_windows(evidence, check):
    root, report, start = evidence
    suite = _xml()
    suite[0].set("file", "tests\\test_security_lint.py")
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = check(root, report, start)
    assert result.returncode == 0, result.stderr


def test_dotdot_in_a_windows_file_field_is_refused(evidence, check):
    root, report, start = evidence
    assert check(root, report, start).returncode == 0
    suite = _xml()
    suite[0].set("file", "tests/../tests/test_security_lint.py".replace("/", os.sep))
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = check(root, report, start)
    assert result.returncode == 1, result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("value", [None, [], {}, [VICTIM, VICTIM], ["../outside.py"],
                                       ["missing.py"], [123], "wrong-type"])
def test_invalid_required_configuration_fails(evidence, check, value):
    root, report, start = evidence
    config = root / "required.json"
    if value is None:
        config.unlink()
    else:
        config.write_text(json.dumps(value))
    assert check(root, report, start).returncode != 0


def test_malformed_required_configuration_fails(evidence, check):
    root, report, start = evidence
    (root / "required.json").write_text("[")
    assert check(root, report, start).returncode != 0


def test_invalid_start_time_fails(evidence, check):
    root, report, _start = evidence
    for start in [0, -1, time.time_ns() + 10**12]:
        assert check(root, report, start).returncode != 0


NATIVE_FILE = "tests/test_native_marks_fixture.py"


def _marks_root(tmp_path: Path, source: str) -> Path:
    root = tmp_path / "marks"
    (root / "tests").mkdir(parents=True)
    (root / NATIVE_FILE).write_text(source, encoding="utf-8")
    return root


def _marks(tmp_path: Path, source: str):
    root = _marks_root(tmp_path, source)
    return checker.native_marks(root, [NATIVE_FILE])


ACCEPTED = (
    ('import pytest\n@pytest.mark.native("posix")\ndef test_a():\n    pass\n',
     {f"{NATIVE_FILE}::test_a": ("posix", None)}),
    ('import pytest\n@pytest.mark.native("nt")\ndef test_a():\n    pass\n',
     {f"{NATIVE_FILE}::test_a": ("nt", None)}),
    ('import pytest\n@pytest.mark.native("posix", variants=("x y", "z"))\ndef test_a():\n    pass\n',
     {f"{NATIVE_FILE}::test_a": ("posix", frozenset({"x y", "z"}))}),
    ('import pytest\nclass TestA:\n    @pytest.mark.native("nt")\n    def test_b(self):\n        pass\n',
     {f"{NATIVE_FILE}::TestA::test_b": ("nt", None)}),
)


@pytest.mark.parametrize("source,expected", ACCEPTED)
def test_each_accepted_form_is_read_to_its_key(tmp_path, source, expected):
    marks = _marks(tmp_path, source)
    assert {key: tuple(mark) for key, mark in marks.items()} == expected


REFUSED = (
    ("import pytest as p\n@p.mark.native('posix')\ndef test_a():\n    pass\n", "native-mark-spelling"),
    ("from pytest import mark\n@mark.native('posix')\ndef test_a():\n    pass\n", "native-mark-spelling"),
    ("from pytest.mark import native\n@native('posix')\ndef test_a():\n    pass\n", "native-mark-spelling"),
    ("import pytest\n@pytest.mark.native\ndef test_a():\n    pass\n", "native-mark-spelling"),
    ("import pytest\n@pytest.mark.native('posix')\nclass TestA:\n    def test_b(self):\n        pass\n",
     "native-mark-spelling"),
    ("import pytest\npytestmark = pytest.mark.native('posix')\ndef test_a():\n    pass\n",
     "native-mark-spelling"),
    ("import pytest\n@pytest.mark.parametrize('x', [pytest.param(1, marks=pytest.mark.native('posix'))])\n"
     "def test_a(x):\n    pass\n", "native-mark-spelling"),
    ("import pytest\nif True:\n    @pytest.mark.native('posix')\n    def test_a():\n        pass\n",
     "native-mark-spelling"),
    ("import pytest\n@pytest.mark.native(os_name)\ndef test_a():\n    pass\n", "native-mark-argument"),
    ("import pytest\n@pytest.mark.native('mac')\ndef test_a():\n    pass\n", "native-mark-host"),
    ("import pytest\n@pytest.mark.native('posix')\n@pytest.mark.native('nt')\ndef test_a():\n    pass\n",
     "native-mark-duplicate"),
    ("import pytest\n@pytest.mark.native('posix', variants=('',))\ndef test_a():\n    pass\n",
     "native-mark-variants"),
    ("import pytest\n@pytest.mark.native('posix', variants=('a', 'a'))\ndef test_a():\n    pass\n",
     "native-mark-variants"),
    ("import pytest\n@pytest.mark.native('posix')\ndef helper():\n    pass\n", "native-mark-target"),
    ("import pytest\n@pytest.mark.native('posix')\ndef test_a():\n    pass\n"
     "def test_a():\n    pass\n", "native-shadowed"),
    ("import pytest\nclass TestA:\n    @pytest.mark.native('posix')\n    def test_b(self):\n        pass\n"
     "class Sub(TestA):\n    pass\n", "native-class-base"),
    ("import pytest\nclass Base:\n    pass\nclass TestA(Base):\n    @pytest.mark.native('posix')\n"
     "    def test_b(self):\n        pass\n", "native-class-base"),
    ("import pytest\nclass TestA:\n    @pytest.mark.native('posix')\n    def test_b(self):\n        pass\n"
     "    def test_b(self):\n        pass\n", "native-shadowed"),
    ("import pytest\nclass TestA:\n    @pytest.mark.native('posix')\n    def test_b(self):\n        pass\n"
     "class TestA:\n    def test_b(self):\n        pass\n", "native-shadowed"),
)


@pytest.mark.parametrize("source,code", REFUSED)
def test_each_other_spelling_or_shape_is_refused_with_its_code(tmp_path, source, code):
    root = _marks_root(tmp_path, source)
    with pytest.raises(checker.CheckError) as raised:
        checker.native_marks(root, [NATIVE_FILE])
    assert raised.value.code == code


def test_exact_match_near_miss_and_bracket_with_colons(tmp_path):
    marks = _marks(tmp_path, (
        'import pytest\n'
        '@pytest.mark.native("posix", variants=("folder handles", "a::b"))\n'
        'def test_f(x):\n    pass\n'))
    key = f"{NATIVE_FILE}::test_f"
    assert checker.native_host(marks, key + "[folder handles]") == "posix"
    assert checker.native_host(marks, key + "[a::b]") == "posix"
    assert checker.native_host(marks, key + "[folder]") is None
    assert checker.native_host(marks, key + "[folder handles extra]") is None
    assert checker.native_host(marks, key) is None
    assert checker.native_host(marks, key + "[unnamed]") is None


def test_unmatched_reports_a_marked_function_and_a_named_variant_with_no_node(tmp_path):
    marks = _marks(tmp_path, (
        'import pytest\n'
        '@pytest.mark.native("posix")\ndef test_gone():\n    pass\n'
        '@pytest.mark.native("nt", variants=("one", "two"))\ndef test_some(x):\n    pass\n'))
    nodes = [f"{NATIVE_FILE}::test_some[one]"]
    assert checker.unmatched(marks, nodes, [NATIVE_FILE]) == [
        f"{NATIVE_FILE}::test_gone",
        f"{NATIVE_FILE}::test_some[two]",
    ]
    assert checker.unmatched(marks, [f"{NATIVE_FILE}::test_gone", f"{NATIVE_FILE}::test_some[one]",
                                     f"{NATIVE_FILE}::test_some[two]"], [NATIVE_FILE]) == []
    assert checker.unmatched(marks, [], ["tests/other.py"]) == []
