"""File-level release evidence through real pytest XML and the public comparator.

Guards:
- dev/release/check_release_test_members.py
- dev/tools/_test_graph/core/release.py::read_native_marks
- tests/security_manifest.py

Whole-file guard reasons:
dev/release/check_release_test_members.py -- every test copies and runs this checker, or loads it by path, and asserts its verdicts.
tests/security_manifest.py -- copied into each scratch project as the policy the checker reads; the expected family, required files and the count of 14 come from it.


Small isolated release-shaped fixtures do not run Cairn's certifying suite.
The independent manifest bytes and expected names come from the real tree.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import NamedTuple
import xml.etree.ElementTree as ET

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
SCRIPT = ROOT / "dev/release/check_release_test_members.py"
MANIFEST = ROOT / "tests/security_manifest.py"
VICTIM = "tests/test_security_lint.py"


def _copy_checker(root: Path) -> None:
    scripts = root / "dev/release"
    scripts.mkdir(parents=True)
    shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
    shutil.copytree(ROOT / "dev/tools/_test_graph", root / "dev/tools/_test_graph",
                    ignore=shutil.ignore_patterns("__pycache__"))


@pytest.fixture
def project(tmp_path: Path) -> Path:
    tests = tmp_path / "tests"
    tests.mkdir(parents=True)
    _copy_checker(tmp_path)
    shutil.copyfile(MANIFEST, tests / MANIFEST.name)
    tree = ast.parse(MANIFEST.read_text(encoding="utf-8"))
    family = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.AnnAssign)
                  and isinstance(node.target, ast.Name)
                  and node.target.id == "SECURITY_FAMILY")
    for name in [*family, "test_security_marker.py"]:
        (tests / name).write_text("def test_pass():\n    assert True\n", encoding="utf-8")
    # The fixture preserves the release option, not the suite's shuffle engine.
    (tmp_path / "conftest.py").write_text(
        'def pytest_addoption(parser):\n'
        '    parser.addoption("--quality-gate-shuffle-seed")\n', encoding="utf-8")
    return tmp_path


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("CAIRN_FULL_SUITE", None)
    env.pop("CAIRN_RELEASE_GATE_ACTIVE", None)
    env.pop("PYTEST_ADDOPTS", None)
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    return env


def _sequence(root: Path, *, omit: str | None = None, adopter: bool = False,
              family: str = "xunit2", preexisting: bool = False) -> subprocess.CompletedProcess:
    report = root / "pytest.xml"
    env = _env()
    if preexisting:
        report.touch(exist_ok=False)
    start = time.time_ns()
    pytest_argv = [sys.executable, "-m", "pytest", "tests", "--quality-gate-shuffle-seed=0",
                   "-o", f"junit_family={family}", "--junitxml", str(report)]
    if omit:
        pytest_argv.extend(["--ignore", omit])
    args = [sys.executable, f"dev/release/{SCRIPT.name}", str(report), "--started-ns", str(start)]
    if adopter:
        args.extend(["--required-files", "required.json"])
    if preexisting:
        return subprocess.run(args, cwd=root, env=env, capture_output=True, text=True, timeout=30)
    tested = subprocess.run(pytest_argv, cwd=root, env=env, capture_output=True, text=True, timeout=30)
    checked = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True, timeout=30)
    return subprocess.CompletedProcess(args, tested.returncode or checked.returncode,
                                       tested.stdout + checked.stdout, tested.stderr + checked.stderr)


@pytest.mark.parametrize("family", ["xunit1", "xunit2"])
def test_actual_pytest_identities_are_accepted_by_the_comparator(project: Path, family: str):
    result = _sequence(project, family=family)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "release membership: PASS: 14 required files" in result.stdout


@pytest.mark.parametrize("omit", [VICTIM, "tests/test_security_marker.py"])
def test_actual_security_omission_fails_after_pytest_passes(project: Path, omit: str):
    result = _sequence(project, omit=omit)
    assert result.returncode != 0
    assert "13 passed" in result.stdout
    assert omit in result.stderr


@pytest.mark.parametrize("omit", [False, True])
def test_adopter_owned_slow_selection_is_independent(project: Path, omit: bool):
    slow = "tests/test_slow.py"
    (project / slow).write_text("def test_slow():\n    assert True\n")
    (project / "required.json").write_text(json.dumps([slow]))
    result = _sequence(project, adopter=True, omit=slow if omit else None)
    assert "passed" in result.stdout
    assert (result.returncode != 0) is omit, result.stdout + result.stderr
    if omit:
        assert slow in result.stderr


def test_pytest_failure_is_preserved_even_if_comparison_passes(project: Path):
    (project / "tests/test_optional.py").write_text(
        "def test_optional():\n    assert False\n")
    result = _sequence(project)
    assert result.returncode == 1
    assert "release membership: PASS" in result.stdout
    assert "1 failed" in result.stdout


def test_comparator_refuses_stale_report(project: Path):
    result = _sequence(project, preexisting=True)
    assert result.returncode != 0
    assert "passed" not in result.stdout


def _xml(*, classname: str = "tests.test_security_lint",
         name: str = "test_ok", outcome: str | None = None) -> ET.Element:
    suite = ET.Element("testsuite", tests="1", failures="0", errors="0", skipped="0")
    case = ET.SubElement(suite, "testcase", classname=classname, name=name)
    if outcome:
        ET.SubElement(case, outcome)
        suite.set({"failure": "failures", "error": "errors", "skipped": "skipped"}[outcome], "1")
    return suite


def _check(root: Path, report: Path, start: int, *, configured: bool = True):
    args = [sys.executable, str(root / "dev/release" / SCRIPT.name), str(report),
            "--started-ns", str(start)]
    if configured:
        args += ["--required-files", str(root / "required.json")]
    return subprocess.run(args, cwd=root, env=_env(), capture_output=True,
                          text=True, timeout=10)


@pytest.fixture
def evidence(project: Path):
    report = project / "report.xml"
    (project / "required.json").write_text(json.dumps([VICTIM]))
    ET.ElementTree(_xml()).write(report, encoding="utf-8")
    # The checker refuses a report older than the run's start. A file system stamps a
    # file from a coarse clock that can read earlier than time.time_ns() (always on
    # Linux, often on Windows), so take the start from the report's own time: a test
    # that rewrites the report then never makes it look older than the start.
    start = report.stat().st_mtime_ns
    return project, report, start


def test_minimal_report_passes(evidence):
    root, report, start = evidence
    assert _check(root, report, start).returncode == 0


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
def test_report_refusals(evidence, fault: str, reason: str):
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
    result = _check(root, report, start)
    assert result.returncode != 0, fault
    assert reason in result.stderr, result.stderr


@pytest.mark.parametrize("file_identity", [
    "//example.invalid/share/test_sample.py",
    r"\\example.invalid\share\test_sample.py",
])
def test_report_rejects_unc_file_identity(evidence, file_identity):
    root, report, start = evidence
    suite = _xml()
    suite.find("testcase").set("file", file_identity)
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = _check(root, report, start)
    assert result.returncode != 0
    assert "invalid test-file identity" in result.stderr, result.stderr


@pytest.mark.skipif(os.name == "nt",
                    reason="on Windows the backslash spelling is accepted; the next test covers it")
def test_backslash_file_field_is_refused_off_windows(evidence):
    root, report, start = evidence
    suite = _xml()
    suite[0].set("file", "tests\\test_security_lint.py")
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = _check(root, report, start)
    assert result.returncode == 1, result.stderr
    assert "invalid test-file identity" in result.stderr


@pytest.mark.skipif(os.name != "nt",
                    reason="pytest writes a backslash file= path only on Windows")
def test_backslash_file_field_is_accepted_on_windows(evidence):
    root, report, start = evidence
    suite = _xml()
    suite[0].set("file", "tests\\test_security_lint.py")
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = _check(root, report, start)
    assert result.returncode == 0, result.stderr


def test_file_field_naming_another_file_is_refused(evidence):
    root, report, start = evidence
    suite = _xml()
    suite[0].set("file", "tests/test_security_marker.py".replace("/", os.sep))
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = _check(root, report, start)
    assert result.returncode == 1, result.stderr
    assert "test file and classname identities disagree" in result.stderr


def test_dotdot_in_a_windows_file_field_is_refused(evidence):
    root, report, start = evidence
    suite = _xml()
    suite[0].set("file", "tests/../tests/test_security_lint.py".replace("/", os.sep))
    ET.ElementTree(suite).write(report, encoding="utf-8")
    result = _check(root, report, start)
    assert result.returncode == 1, result.stderr
    assert "not a canonical relative path" in result.stderr


@pytest.mark.parametrize("value", [None, [], {}, [VICTIM, VICTIM], ["../outside.py"],
                                       ["missing.py"], [123], "wrong-type"])
def test_invalid_required_configuration_fails(evidence, value):
    root, report, start = evidence
    config = root / "required.json"
    if value is None:
        config.unlink()
    else:
        config.write_text(json.dumps(value))
    assert _check(root, report, start).returncode != 0


def test_malformed_required_configuration_fails(evidence):
    root, report, start = evidence
    (root / "required.json").write_text("[")
    assert _check(root, report, start).returncode != 0


def test_invalid_start_time_fails(evidence):
    root, report, _start = evidence
    for start in [0, -1, time.time_ns() + 10**12]:
        assert _check(root, report, start).returncode != 0


def test_empty_security_manifest_is_not_a_pass(evidence):
    root, report, start = evidence
    (root / "tests/security_manifest.py").write_text("SECURITY_FAMILY: dict = {}")
    assert _check(root, report, start, configured=False).returncode != 0


# --- Cairn's own run: a skip the source `native` mark names for the other platform ---
#
# The fixtures below use a small policy of their own, with a digest computed the
# way tests/security_manifest.py computes it, so each test can break exactly one
# thing. The checker reads the policy as literals and never imports the file.
# Refusals are told apart by the stable identifier in square brackets at the end
# of the failure line, never by wording.

ALPHA = "tests/test_alpha.py"
BETA = "tests/test_beta.py"
MARKER = "tests/test_security_marker.py"
REQUIRED = [ALPHA, BETA, MARKER]
NATIVE = {
    "nt": [f"{ALPHA}::test_win_one", f"{ALPHA}::test_win_two",
           f"{BETA}::TestNative::test_win[a-b]"],
    "posix": [f"{ALPHA}::test_posix_one", f"{ALPHA}::test_posix_two",
              f"{BETA}::TestNative::test_posix[a-b]"],
}
HOSTS = ["nt", "posix"]


def _other(host: str) -> str:
    return "posix" if host == "nt" else "nt"


NATIVE_SOURCE = {
    ALPHA: (
        "import pytest\n\n"
        "def test_pass():\n    assert True\n\n"
        "@pytest.mark.native(\"nt\")\ndef test_win_one():\n    assert True\n\n"
        "@pytest.mark.native(\"nt\")\ndef test_win_two():\n    assert True\n\n"
        "@pytest.mark.native(\"posix\")\ndef test_posix_one():\n    assert True\n\n"
        "@pytest.mark.native(\"posix\")\ndef test_posix_two():\n    assert True\n"
    ),
    BETA: (
        "import pytest\n\n"
        "def test_pass():\n    assert True\n\n"
        "class TestNative:\n"
        "    @pytest.mark.native(\"nt\", variants=(\"a-b\",))\n"
        "    def test_win(self):\n        assert True\n\n"
        "    @pytest.mark.native(\"posix\", variants=(\"a-b\",))\n"
        "    def test_posix(self):\n        assert True\n"
    ),
}


def _native_project(tmp_path: Path) -> Path:
    (tmp_path / "tests").mkdir(parents=True)
    _copy_checker(tmp_path)
    (tmp_path / "tests/security_manifest.py").write_text(
        "SECURITY_FAMILY: dict = {'test_alpha.py': 1, 'test_beta.py': 2}\n", encoding="utf-8")
    for path in REQUIRED:
        (tmp_path / path).write_text(
            NATIVE_SOURCE.get(path, "def test_pass():\n    assert True\n"), encoding="utf-8")
    return tmp_path


Case = tuple[str, str, str | None, str | None]


def _identity(node: str) -> tuple[str, str]:
    """The (classname, name) pytest writes into its JUnit report for a node ID."""
    head, bracket, label = node.partition("[")
    path, *classes, leaf = head.split("::")
    classname = ".".join([path.removesuffix(".py").replace("/", "."), *classes])
    return classname, leaf + bracket + label


def _ok(node: str) -> Case:
    return (*_identity(node), None, None)


def _skip(node: str, kind: str | None = "pytest.skip", outcome: str = "skipped") -> Case:
    return (*_identity(node), outcome, kind)


def _passes(omit: tuple[str, ...] = ()) -> list[Case]:
    return [_ok(f"{path}::test_pass") for path in REQUIRED if path not in omit]


def _report(root: Path, cases: list[Case]) -> tuple[Path, int]:
    start = time.time_ns()
    suite = ET.Element("testsuite", name="pytest")
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for classname, name, outcome, kind in cases:
        case = ET.SubElement(suite, "testcase", classname=classname, name=name)
        counts["tests"] += 1
        if outcome:
            child = ET.SubElement(case, outcome)
            if kind is not None:
                child.set("type", kind)
            counts[{"failure": "failures", "error": "errors", "skipped": "skipped"}[outcome]] += 1
    suite.attrib.update({key: str(value) for key, value in counts.items()})
    report = root / "native-report.xml"
    ET.ElementTree(suite).write(report, encoding="utf-8")
    # The checker refuses a report older than the run's start. Windows stamps a new
    # file from a coarse clock that can read earlier than time.time_ns(), so stamp it.
    stamp = time.time_ns()
    os.utime(report, ns=(stamp, stamp))
    return report, start


class Verdict(NamedTuple):
    status: int
    stdout: str
    stderr: str

    @property
    def code(self) -> str | None:
        found = re.search(r"\[([a-z][a-z0-9-]*)\]\s*\Z", self.stderr)
        return found.group(1) if found else None


_SIMULATE_HOST = '''
import importlib.util
import sys

script, host, *args = sys.argv[1:]
spec = importlib.util.spec_from_file_location("cairn_release_members_under_test", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module._host_tag = lambda: host
raise SystemExit(module.main(args))
'''


@pytest.fixture
def judge():
    """Run the public entry in a child, replacing the host helper for simulated hosts."""
    def run(root: Path, report: Path, start: int, *, host: str | None = None,
            configured: bool = False) -> Verdict:
        if host is None:
            result = _check(root, report, start, configured=configured)
            return Verdict(result.returncode, result.stdout, result.stderr)
        argv = [str(report), "--started-ns", str(start), "--root", str(root)]
        if configured:
            argv += ["--required-files", str(root / "required.json")]
        script = root / "dev/release" / SCRIPT.name
        result = subprocess.run([sys.executable, "-B", "-c", _SIMULATE_HOST, str(script), host, *argv],
                                cwd=root, env=_env(), capture_output=True, text=True, timeout=10)
        return Verdict(result.returncode, result.stdout, result.stderr)
    return run


def _refused(verdict: Verdict, code: str) -> None:
    assert verdict.status != 0, verdict.stdout
    assert verdict.code == code, verdict.stderr


@pytest.mark.parametrize("host", HOSTS)
def test_exact_other_platform_skips_beside_a_pass_are_accepted(tmp_path, judge, host):
    root = _native_project(tmp_path)
    cases = [*_passes(), *(_skip(node) for node in NATIVE[_other(host)])]
    report, start = _report(root, cases)
    verdict = judge(root, report, start, host=host)
    assert verdict.status == 0, verdict.stderr


@pytest.mark.parametrize("host", HOSTS)
def test_listed_skips_never_stand_in_for_a_passing_case(tmp_path, judge, host):
    root = _native_project(tmp_path)
    skips = [_skip(node) for node in NATIVE[_other(host)] if node.startswith(ALPHA)]
    assert len(skips) == 2
    report, start = _report(root, [*_passes(omit=(ALPHA,)), *skips])
    _refused(judge(root, report, start, host=host), "required-file-no-pass")


@pytest.mark.parametrize("host", HOSTS)
def test_a_skip_on_the_listed_platform_itself_refuses(tmp_path, judge, host):
    root = _native_project(tmp_path)
    report, start = _report(root, [*_passes(), _skip(NATIVE[host][0])])
    _refused(judge(root, report, start, host=host), "skip-same-platform")


@pytest.mark.parametrize("node", [
    f"{ALPHA}::test_unlisted",
    f"{BETA}::TestNative::test_unlisted[a-b]",
    f"{MARKER}::test_win_one",
])
def test_an_unlisted_skip_refuses(tmp_path, judge, node):
    root = _native_project(tmp_path)
    report, start = _report(root, [*_passes(), _skip(node)])
    _refused(judge(root, report, start, host="posix"), "skip-unlisted")


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("kind", ["pytest.xfail", None, "", "pytest.skipped"])
def test_a_skip_that_is_not_a_genuine_pytest_skip_refuses(tmp_path, judge, host, kind):
    root = _native_project(tmp_path)
    report, start = _report(root, [*_passes(), _skip(NATIVE[_other(host)][0], kind=kind)])
    _refused(judge(root, report, start, host=host), "skip-not-genuine")


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("outcome", ["failure", "error"])
def test_a_listed_node_that_fails_or_errors_refuses(tmp_path, judge, host, outcome):
    root = _native_project(tmp_path)
    report, start = _report(
        root, [*_passes(), _skip(NATIVE[_other(host)][0], kind=None, outcome=outcome)])
    _refused(judge(root, report, start, host=host), "required-case-failed")


def test_two_cases_for_one_native_node_refuse(tmp_path, judge):
    node = NATIVE["nt"][2]
    classname, name = _identity(node)
    assert classname == "tests.test_beta.TestNative"
    root = _native_project(tmp_path)
    first = (classname, name, "skipped", "pytest.skip")
    report, start = _report(root, [*_passes(), first])
    assert judge(root, report, start, host="posix").status == 0
    # Same node, spelled with a different class/name split.
    twin = ("tests.test_beta", "TestNative::" + name, "skipped", "pytest.skip")
    report, start = _report(root, [*_passes(), first, twin])
    _refused(judge(root, report, start, host="posix"), "identity-ambiguous")


MISLABELS = {
    "wrong-class": lambda classname, name: (classname.rsplit(".", 1)[0] + ".TestOther", name),
    "no-class": lambda classname, name: (classname.rsplit(".", 1)[0], name),
    "extra-class": lambda classname, name: (classname + ".TestInner", name),
    "wrong-label": lambda classname, name: (classname, name.replace("a-b", "a-c")),
    "no-label": lambda classname, name: (classname, name.split("[")[0]),
    "extra-label": lambda classname, name: (classname, name + "[x]"),
    "wrong-file": lambda classname, name: (classname.replace("test_beta", "test_alpha"), name),
    "wrong-name": lambda classname, name: (classname, name.replace("test_", "test_x", 1)),
}


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("label", sorted(MISLABELS))
def test_a_mislabelled_identity_is_not_the_listed_node(tmp_path, judge, host, label):
    node = NATIVE[_other(host)][2]
    assert "TestNative" in node and node.endswith("[a-b]")
    classname, name = MISLABELS[label](*_identity(node))
    assert (classname, name) != _identity(node)
    root = _native_project(tmp_path)
    report, start = _report(root, [*_passes(), (classname, name, "skipped", "pytest.skip")])
    _refused(judge(root, report, start, host=host), "skip-unlisted")


@pytest.mark.parametrize("host", HOSTS)
def test_an_adopter_owned_list_still_refuses_any_skip(tmp_path, judge, host):
    root = _native_project(tmp_path)
    (root / "required.json").write_text(json.dumps([ALPHA]))
    report, start = _report(root, [_ok(f"{ALPHA}::test_pass"), _skip(NATIVE[_other(host)][0])])
    _refused(judge(root, report, start, host=host, configured=True), "required-case-skipped")




# --- Source native marks: the reader, the matcher and the absence check. ---

NATIVE_FILE = "tests/test_native_marks_fixture.py"


def _checker():
    spec = importlib.util.spec_from_file_location("cairn_native_marks_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _marks_root(tmp_path: Path, source: str) -> Path:
    root = tmp_path / "marks"
    (root / "tests").mkdir(parents=True)
    (root / NATIVE_FILE).write_text(source, encoding="utf-8")
    return root


def _marks(tmp_path: Path, source: str):
    root = _marks_root(tmp_path, source)
    checker = _checker()
    return checker, checker.native_marks(root, [NATIVE_FILE])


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
    _, marks = _marks(tmp_path, source)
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
    checker = _checker()
    with pytest.raises(checker.CheckError) as raised:
        checker.native_marks(root, [NATIVE_FILE])
    assert raised.value.code == code


def test_exact_match_near_miss_and_bracket_with_colons(tmp_path):
    checker, marks = _marks(tmp_path, (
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
    checker, marks = _marks(tmp_path, (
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
