# SPDX-License-Identifier: MIT
"""Reference verification dispatch and a native MATLAB driver case.

Guards:
- tests/verify_reference_graph.py::main
- dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m

Whole-file guard reasons:
dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m — the actual driver resolves the fixture origins, collects its case and reports the outcome.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dev.tools._test_graph.languages.native import child_env
from tests import verify_reference_graph as verifier
from tests._repo_root import repository_root


pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="the native reference verification runs on the Mac")


def test_reference_verifier_dispatches_requested_translation(tmp_path, monkeypatch):
    project = tmp_path / "reference-model" / "python"
    project.mkdir(parents=True)
    (project / "pyproject.toml").write_text('[project]\nname = "reference-fixture"\n', encoding="utf-8")
    library = tmp_path / "r-library"
    library.mkdir()
    dispatched = []

    def record(source, language, *, r_library):
        dispatched.append((source, language, r_library))

    monkeypatch.setattr(verifier, "repository_root", lambda _: tmp_path)
    monkeypatch.setattr(verifier, "verify", record)
    monkeypatch.setattr(sys, "argv", ["verify_reference_graph.py", "python", "--r-library", str(library)])
    verifier.main()
    assert dispatched == [(tmp_path, "python", library)]


def test_matlab_driver_reports_one_requested_case(tmp_path):
    launcher = Path("/usr/local/bin/matlab")
    root = repository_root(Path(__file__))
    driver = root / "dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m"
    work = tmp_path.resolve()
    setup = work / "setup_reference_fixture.m"
    setup.write_text("function setup_reference_fixture\nend\n", encoding="ascii")
    test_file = work / "testReferenceFixture.m"
    test_file.write_text(
        "function tests = testReferenceFixture\n"
        "tests = functiontests(localfunctions);\n"
        "end\n"
        "function testArithmetic(testCase)\n"
        "verifyEqual(testCase, 2 + 3, 5);\n"
        "end\n",
        encoding="ascii",
    )
    request = {
        "protocol": 1,
        "commit": "a" * 40,
        "root": str(work),
        "driver": str(driver),
        "setup": str(setup),
        "setup_name": setup.stem,
        "files": [{"path": test_file.name, "absolute": str(test_file),
                   "name": test_file.stem, "bindings": []}],
    }
    request_path = work / "request.json"
    report_path = work / "report.json"
    request_path.write_text(json.dumps(request), encoding="utf-8")
    (work / "startup.m").write_text("% Use the temporary startup folder.\n", encoding="ascii")
    preferences = work / "preferences"
    preferences.mkdir()
    shutil.copyfile(launcher.resolve(strict=True).with_name(".matlab7rc.sh"), work / ".matlab7rc.sh")
    env = child_env({
        "MATLAB_PREFDIR": str(preferences),
        "CAIRN_MATLAB_GRAPH_DRIVER": str(driver),
        "CAIRN_MATLAB_GRAPH_REQUEST": str(request_path),
        "CAIRN_MATLAB_GRAPH_REPORT": str(report_path),
    })
    start = ("restoredefaultpath; addpath(fileparts(getenv('CAIRN_MATLAB_GRAPH_DRIVER')), '-begin'); "
             "test_graph_matlab_runner")
    result = subprocess.run([launcher, "-sd", work, "-batch", start], cwd=work, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["protocol"] == 1
    assert report["commit"] == request["commit"]
    assert report["driver"] == str(driver) and report["setup"] == str(setup)
    (file,) = report["files"]
    assert file["path"] == test_file.name and file["origin"] == str(test_file)
    name = "testReferenceFixture/testArithmetic"
    assert file["collected"] == [name]
    (outcome,) = file["outcomes"]
    assert outcome["name"] == name
    assert outcome["passed"] is True and outcome["failed"] is False and outcome["incomplete"] is False
