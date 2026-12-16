# SPDX-License-Identifier: MIT
"""Reference verification dispatch and a native MATLAB driver case.

Guards:
- reference-model/reference_cli.py::main
- reference-model/reference_cli.py::verify
- dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m

Whole-file guard reasons:
dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m — program
"""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dev.tools._test_graph.core.process import child_env
from tests._repo_root import repository_root


pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="the native reference verification runs on the Mac")


def test_reference_verifier_dispatches_requested_translation(tmp_path, monkeypatch):
    root = repository_root(Path(__file__))
    spec = importlib.util.spec_from_file_location("reference_cli", root / "reference-model/reference_cli.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    source = tmp_path / "repository"
    files = {
        "install/scaffold.py": "committed installer",
        "templates/graph.py": "committed graph",
        "reference-model/commands.json": "committed commands",
        "reference-model/python/src/groundwater/__init__.py": "committed Python comparison",
    }
    for name in ("r", "matlab"):
        files[f"reference-model/{name}/pyproject.toml"] = (
            '[tool.cairn_reference]\ncanary = "tests/canary"\naffected = "tests/affected"\n'
            f'unaffected = "tests/{name}"\n'
        )
    for name, value in files.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    cli.git(source, "init", "-q")
    cli.git(source, "add", "--all")
    cli.git(source, "commit", "-qm", "Reference inputs")
    revision = cli.git(source, "rev-parse", "HEAD").decode().strip()
    library = tmp_path / "r-library"
    library.mkdir()

    def refuse_persistent_folder():
        pytest.fail("verification looked for the persistent run folder")

    verify = cli.verify
    dispatched = []
    checked_library = []

    def move_checkout(checkout, language, **options):
        assert checkout == source
        if not dispatched:
            path = source / "reference-model/commands.json"
            path.write_text("later commands", encoding="utf-8")
            cli.git(source, "commit", "-qm", "Later changes", "--", path)
            (source / "templates/untracked.py").touch()
        return verify(checkout, language, **options)

    def read_export(snapshot, pinned, language, folder):
        assert snapshot != source
        assert pinned == revision == cli.git(snapshot, "rev-parse", "HEAD").decode().strip()
        assert {name: (snapshot / name).read_text(encoding="utf-8") for name in files} == files
        assert not (snapshot / "templates/untracked.py").exists()
        return snapshot / "reference-model" / language

    def check_library(project, store, *, temp_parent):
        assert store == library
        assert project.is_relative_to(temp_parent)
        checked_library.append(store)

    def stop_before_graph(project, *_args):
        dispatched.append(project.name)
        raise RuntimeError("stop before the model graph")

    monkeypatch.setattr(cli, "modeling_folder", refuse_persistent_folder)
    monkeypatch.setattr(cli, "verify", move_checkout)
    monkeypatch.setattr(cli, "prepare", read_export)
    monkeypatch.setattr(cli, "configure_r_test_library", check_library)
    monkeypatch.setattr(cli, "_test_graph", stop_before_graph)
    assert cli.main(["r", "matlab", "verify", "--r-library", str(library)], source=source, log=io.StringIO()) == 1
    assert dispatched == ["r", "matlab"]
    assert checked_library == [library]
    assert cli.main(["r", "verify"], source=source, log=io.StringIO()) == 2
    assert dispatched == ["r", "matlab"]
    with pytest.raises(SystemExit) as error:
        cli.main(["r", "unknown", "verify"], source=source)
    assert error.value.code == 2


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
