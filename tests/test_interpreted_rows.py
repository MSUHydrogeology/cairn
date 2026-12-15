"""The interpreted rows and the launch interface, with no toolchain installed: each row's limits, refusals and reports,
progress and parallel files on a stub row, and a launcher run (each refusal, what a stub receives, a timeout, nothing
saved here) with the remote half's checks on a local repository.

Guards:
- dev.tools._test_graph.core.formats.ProgressReader
- dev.tools._test_graph.languages.interpreted._child
- dev.tools._test_graph.core.formats.progress_file_line
- dev.tools._test_graph.languages.interpreted.python_program
- dev.tools._test_graph.languages.interpreted.validate_report
- dev/tools/_test_graph/languages/javascript/runner.py::_child
- dev/tools/_test_graph/languages/julia/runner.py::_child
- dev.tools._test_graph.languages.launch.folder
- dev.tools._test_graph.languages.launch.validate_report
- dev/tools/_test_graph/languages/matlab/runner.py::project_inputs
- dev/tools/_test_graph/languages/python/runner.py::start_pytest
- dev/tools/_test_graph/languages/r/runner.py::_child
- dev/tools/_test_graph/languages/rust/runner.py::_execute
- dev.tools._test_graph.core.launcher.forwarded
- dev.tools._test_graph.core.launcher.resolve
- dev.tools.remote.launch
- dev.tools.remote.launch_here
- dev.tools._test_graph.languages.launch.acquisition
- dev.tools._test_graph.languages.interpreted.identity
- dev.tools._test_graph.languages.interpreted.run
- dev.tools._test_graph.languages.interpreted.run_unit
- dev.tools._test_graph.languages.interpreted.scratch_env
- dev.tools._test_graph.languages.interpreted.project_facts
- dev.tools._test_graph.languages.launch.begin
- dev.tools._test_graph.languages.launch.check_after
- dev.tools._test_graph.languages.launch.committed_file
- dev.tools._test_graph.languages.launch.head_tracked
- dev.tools._test_graph.languages.launch.recorded_program
- dev.tools._test_graph.languages.python.runner.observe_project_python
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.launcher.check_identity
- dev.tools._test_graph.core.launcher.run
- dev.tools._test_graph.core.config.validate_table
- dev.tools._test_graph.languages.interpreted.rows
- dev.tools._test_graph.languages.launch.check_scope
- dev.tools._test_graph.languages.launch.parse_lines
- dev.tools._test_graph.core.process.run_child
- dev.tools._test_graph.languages.launch.source_hashes
- dev.tools.remote.identity
- dev.tools.remote.main
- dev/tools/_test_graph/languages/matlab/runner.py::_execute
- dev/tools/_test_graph/languages/r/runner.py::split_report

"""
from __future__ import annotations

import base64
import dataclasses
import hashlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import textwrap
import threading
import tempfile
import time
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink, place_program

ROOT = repository_root(Path(__file__))
native = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")
interpreted = importlib.import_module("dev.tools._test_graph.languages.interpreted")
launcher = importlib.import_module("dev.tools._test_graph.core.launcher")
remote_tool = importlib.import_module("dev.tools.remote")
store = importlib.import_module("dev.tools._test_graph.core.store")
from dev.tools._test_graph.core import environment
formats = importlib.import_module("dev.tools._test_graph.core.formats")
select = importlib.import_module("dev.tools._test_graph.core.select")
from dev.tools._test_graph.core import config as graph_config

COMMIT = "a" * 40
ROWS = {name: row for name, row in interpreted.rows().items() if name != "python"}
FOLDER = Path("/scratch/one")
CHECKOUT = Path("/checkout")
DRIVER = CHECKOUT / "dev/tools/driver"
CONFIG = {"plugins": {"julia": {"setup": "julia/setup.jl"}, "r": {"setup": "r/setup.R"}},
          "toolFolder": "dev/tools"}


def _runtime(**more):
    return {"path": "/opt/tool/bin/tool", "depot": "", "stdlib": "/opt/julia/stdlib", "library": "/opt/r/library",
            "cargo_home": "/host/cargo", "rustc_path": "/opt/rustc", **more}


def _request(root: Path, names=("tests/a.test.js",)):
    return {"commit": COMMIT, "root": str(root), "driver": "d", "setup": "s",
            "files": [{"path": name, "absolute": str(root / name)} for name in names]}


# ---------------------------------------------------------------------------
# The child's limits: the argument list and environment each row builds
# ---------------------------------------------------------------------------


def _recorded(monkeypatch, row, config=CONFIG, **runtime):
    """Run a row's launch of one child with ``run_child`` replaced; return the argument list and environment it got."""
    seen = []

    def record(argv, env, cwd, limits, **options):
        seen.append((argv, env, cwd, limits, options))
        return 0, b"", b"end\n"

    monkeypatch.setattr(process, "run_child", record)
    launch = SimpleNamespace(runtime=_runtime(**runtime), root=CHECKOUT, config=config, commit=COMMIT,
                             driver_path=DRIVER, setup_path=CHECKOUT / "setup")
    interpreted._child(row, interpreted.Unit(launch, [], FOLDER, (), None))
    return seen[0]


@pytest.mark.parametrize("name", ["javascript", "julia", "r"])
def test_each_language_child_carries_the_declared_settings(monkeypatch, name):
    kernel = process.paths.session_kernel()
    monkeypatch.setattr(kernel, "project_setting_variables", lambda root, *, include_unset: {"CAIRN_SETTING_X": "recorded"})
    assert _recorded(monkeypatch, ROWS[name])[1]["CAIRN_SETTING_X"] == "recorded"
    held = {**CONFIG, "release_env_drop": ["cairn_setting_x"]}
    assert "CAIRN_SETTING_X" not in _recorded(monkeypatch, ROWS[name], config=held)[1]


def test_javascript_child_runs_under_node_permission_with_one_write_folder(monkeypatch, tmp_path):
    argv, env, cwd, limits, options = _recorded(monkeypatch, ROWS["javascript"], {**CONFIG, "environment_root": tmp_path})
    assert argv == ["/opt/tool/bin/tool", "--permission", f"--allow-fs-read={CHECKOUT}", f"--allow-fs-read={FOLDER}",
                    f"--allow-fs-write={FOLDER}", str(DRIVER)]
    assert env == process.child_env({"TMPDIR": str(FOLDER)}) and cwd == FOLDER
    assert limits == {"seconds": 3600, "output": 16 << 20} and options["report"] is True


def test_julia_child_has_no_startup_file_a_temporary_depot_first_and_a_fixed_load_path(monkeypatch, tmp_path):
    config = {**CONFIG, "environment_root": tmp_path}
    argv, env, *_ = _recorded(monkeypatch, ROWS["julia"], config, depot="/host/depot")
    assert argv == ["/opt/tool/bin/tool", "--startup-file=no", "--history-file=no", str(DRIVER)]
    assert env == process.child_env({"TMPDIR": str(FOLDER), "JULIA_DEPOT_PATH": f"{FOLDER}{os.pathsep}/host/depot",
                                    "JULIA_PKG_OFFLINE": "true", "JULIA_LOAD_PATH": f"@stdlib{os.pathsep}{CHECKOUT / 'julia'}"})
    argv, env, *_ = _recorded(monkeypatch, ROWS["julia"], config)
    assert env["JULIA_DEPOT_PATH"] == str(FOLDER)


def test_r_child_is_vanilla_with_a_user_library_that_does_not_exist(monkeypatch, tmp_path):
    argv, env, *_ = _recorded(monkeypatch, ROWS["r"], {**CONFIG, "environment_root": tmp_path})
    assert argv == ["/opt/tool/bin/tool", "--vanilla", str(DRIVER)]
    assert env == process.child_env({"TMPDIR": str(FOLDER), "R_LIBS_USER": str(FOLDER / "no-user-library")})
    assert not Path(env["R_LIBS_USER"]).exists()


def test_cargo_runs_offline_and_locked_with_only_its_own_variables(monkeypatch, tmp_path):
    rust = importlib.import_module("dev.tools._test_graph.languages.rust.runner")
    seen = []
    stop = ValueError()

    def record(argv, env, cwd, limits, **options):
        seen.append((argv, env))
        raise stop

    monkeypatch.setattr(process, "run_child", record)
    monkeypatch.setattr(rust, "_toml", lambda *_: {})
    launch = SimpleNamespace(runtime=_runtime(version="1", path="/opt/cargo"), root=CHECKOUT, tracked={},
                             config={"plugins": {"rust": {"setup": "rust/Cargo.toml"}}, "environment_root": tmp_path},
                             commit=COMMIT)
    with pytest.raises(ValueError) as refusal:
        rust._execute(interpreted.Unit(launch, [], FOLDER, (), None))
    assert refusal.value is stop
    argv, env = seen[0]
    assert "--offline" in argv and "--locked" in argv and argv[argv.index("--manifest-path") + 1] == str(CHECKOUT / "rust/Cargo.toml")
    assert env == process.child_env({"TMPDIR": str(FOLDER), "CARGO_HOME": "/host/cargo", "CARGO_NET_OFFLINE": "true",
                                    "CARGO_TARGET_DIR": str(FOLDER / "target"), "RUSTC": "/opt/rustc"})


def test_pytest_starts_with_the_fixed_argument_list(monkeypatch):
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    config = graph_config.load_config(ROOT / "dev/tools")
    seen = []

    def record(argv, **options):
        seen.append((argv, options["env"]))
        return subprocess.CompletedProcess(argv, 4)

    monkeypatch.setattr(python, "launch_pytest", record)
    assert python.start_pytest(ROOT, ["tests/test_interpreted_rows.py"], config=config) == (4, None)
    argv, env = seen[0]
    assert argv[:5] == [sys.executable, "-m", "pytest", "-c", str(ROOT / config["plugins"]["python"]["pytest_config"])]
    rest = argv[3:]
    assert rest[rest.index("-m") + 1] == environment.mark_expr(config)
    assert argv[-2:] == ["--", "tests/test_interpreted_rows.py"]
    assert not {"PYTEST_ADDOPTS", "PYTEST_PLUGINS", "CAIRN_FULL_SUITE"} & set(env)
    kernel = python.test_graph_paths.session_kernel()
    monkeypatch.setattr(kernel, "project_setting_variables", lambda root: {"CAIRN_SETTING_X": "recorded"})
    python.start_pytest(ROOT, ["tests/test_interpreted_rows.py"], config=config)
    assert seen[1][1]["CAIRN_SETTING_X"] == "recorded"
    python.start_pytest(ROOT, ["tests/test_interpreted_rows.py"], config={**config, "release_env_drop": ["cairn_setting_x"]})
    assert "CAIRN_SETTING_X" not in seen[2][1]


# ---------------------------------------------------------------------------
# Refusals every row shares
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(ROWS))
def test_a_program_inside_the_checkout_is_refused(tmp_path, monkeypatch, name):
    row = ROWS[name]
    program = tmp_path / "bin" / "tool"
    program.parent.mkdir()
    program = place_program(program, f"#!{sys.executable}\nprint('v26.0.0')\n")
    monkeypatch.setenv(row.env, str(program))
    monkeypatch.setattr(sys, "platform", "darwin")
    def unexpected_probe(*args, **kwargs):
        pytest.fail("checkout program reached the version probe")

    monkeypatch.setattr(process, "run_child", unexpected_probe)
    with pytest.raises(ValueError) as refused:
        interpreted.identity(row, tmp_path, config=CONFIG)
    assert row.env in str(refused.value)


@pytest.mark.parametrize("name", sorted(ROWS))
def test_a_row_without_a_program_setting_is_refused(tmp_path, monkeypatch, name):
    row = dataclasses.replace(ROWS[name], default=None)
    monkeypatch.delenv(row.env, raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    with pytest.raises(ValueError) as refused:
        interpreted.identity(row, tmp_path, config=CONFIG)
    assert row.env in str(refused.value)


@pytest.mark.parametrize("name", sorted(ROWS))
def test_begin_checks_scope_for_every_row(tmp_path, monkeypatch, name):
    """A launch that skipped ``check_scope`` would pass this path to the acquisition and fail with another error."""
    row = dataclasses.replace(ROWS[name], precheck=None)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(interpreted, "identity", lambda row, root, *, config: {})

    def unexpected_acquisition(*args, **kwargs):
        pytest.fail("out-of-scope file reached acquisition")

    monkeypatch.setattr(interpreted.shared, "acquisition", unexpected_acquisition)
    config = {"plugins": {name: {"tests": "tests/" + name, "setup": "setup"}}, "testsPrefix": "tests/",
              "toolFolder": "dev/tools"}
    with pytest.raises(ValueError):
        interpreted.run(row, tmp_path, ("elsewhere/x.txt",), config=config)


def test_matlab_reports_no_live_progress():
    matlab = importlib.import_module("dev.tools._test_graph.languages.matlab.runner")
    assert matlab.live_progress is False


def test_a_report_with_a_foreign_or_unchecked_line_gives_no_pass(tmp_path):
    js = importlib.import_module("dev.tools._test_graph.languages.javascript.runner")
    runtime = {"path": "/opt/tool/bin/tool", "version": "v26.0.0"}
    text = (f"commit\t{COMMIT}\nruntime\t{runtime['path']}\t{runtime['version']}\n"
            f"file\ttests/a.test.js\t{tmp_path / 'tests/a.test.js'}\nplan\ttests/a.test.js\tone\n"
            "case\ttests/a.test.js\tone\tpassed\t0.1\n")
    request = _request(tmp_path)
    assert js.validate_report((text + "end\n").encode(), request, {}, runtime)["files"]
    for extra in ("package\tbase\t4.4.3\t/opt/r/library/base\n", "origin\tf\t/x/y.R\n", "extra\tline\n"):
        with pytest.raises(ValueError):
            js.validate_report((text + extra + "end\n").encode(), request, {}, runtime)
    with pytest.raises(ValueError):
        js.validate_report(text.encode(), request, {}, runtime)  # cut short: no closing line


def test_r_takes_its_extra_lines_out_before_the_strict_parse(tmp_path):
    r = importlib.import_module("dev.tools._test_graph.languages.r.runner")
    lines, removed = ROWS["r"].filter(b"commit\tx\npackage\tbase\t4.4.3\t/lib/base\norigin\tf\t/x/y.R\nend\n")
    assert lines == "commit\tx\nend\n" and removed == ([("base", "4.4.3", "/lib/base")], [("f", "/x/y.R")])
    assert r.split_report(b"commit\tx\nend\n")[1:] == ([], [])


# ---------------------------------------------------------------------------
# The identity binds this file
# ---------------------------------------------------------------------------


def test_a_changed_interpreted_file_changes_the_identity(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    base = root / "dev/tools/_test_graph/languages"
    (base / "javascript").mkdir(parents=True)
    languages = ROOT / "dev/tools/_test_graph/languages"
    for name in ("launch.py", "interpreted.py", "javascript/runner.py", "javascript/test_graph_javascript_runner.js"):
        shutil.copyfile(languages / name, base / name)
    (root / "dev/tools/_test_graph/core").mkdir(parents=True)
    shutil.copyfile(ROOT / "dev/tools/_test_graph/core/process.py", root / "dev/tools/_test_graph/core/process.py")
    program = tmp_path / "bin" / "node"
    program.parent.mkdir()
    program = place_program(program, f"#!{sys.executable}\nprint('v26.0.0')\n")
    monkeypatch.setenv("CAIRN_NODE", str(program))
    monkeypatch.setattr(sys, "platform", "darwin")
    config = {"plugins": {"javascript": {"setup": "setup.js"}}, "toolFolder": "dev/tools"}
    before = interpreted.identity(ROWS["javascript"], root, config=config)
    assert set(before) >= {"launch_sha256", "process_sha256", "bridge_sha256", "driver_sha256", "interpreted_sha256"}
    (base / "interpreted.py").write_text((base / "interpreted.py").read_text() + "\n# changed\n")
    after = interpreted.identity(ROWS["javascript"], root, config=config)
    assert after["interpreted_sha256"] != before["interpreted_sha256"]
    assert {key: value for key, value in after.items() if key != "interpreted_sha256"} == {
        key: value for key, value in before.items() if key != "interpreted_sha256"}


# ---------------------------------------------------------------------------
# One child per file, progress and parallel files, on a stub row
# ---------------------------------------------------------------------------

_STUB = textwrap.dedent('''\
    #!{python}
    import os, sys, time
    from pathlib import Path
    if sys.argv[1:] == ["--version"]:
        print("v1.0")
        raise SystemExit(0)
    request = [line.split("\\t") for line in sys.stdin.read().splitlines()]
    commit = next(line[1] for line in request if line[0] == "commit")
    files = [(line[1], line[2]) for line in request if line[0] == "file"]
    log = Path(os.environ["STUB_LOG"])
    with log.open("a") as handle:
        handle.write(f"start {{time.monotonic()}} {{os.environ['TMPDIR']}} {{[name for name, _ in files]}}\\n")
    time.sleep(float(os.environ.get("STUB_SLEEP", "0")))
    out = os.fdopen(int(os.environ["CAIRN_REPORT_FD"]), "w")
    out.write(f"commit\\t{{commit}}\\nruntime\\t{{Path(sys.argv[0]).resolve()}}\\tv1.0\\n")
    for name, absolute in files:
        fail = os.environ.get("STUB_FAIL")
        outcome = "failed" if fail and fail in name else "passed"
        out.write(f"file\\t{{name}}\\t{{absolute}}\\nplan\\t{{name}}\\tcase\\ncase\\t{{name}}\\tcase\\t{{outcome}}\\t0.01\\n")
    out.write("end\\n")
    out.close()
    with log.open("a") as handle:
        handle.write(f"end {{time.monotonic()}}\\n")
    ''')


def _git(root, *args):
    return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", *args],
                          cwd=root, check=True, capture_output=True, text=True)


@pytest.fixture
def matlab_project(tmp_path, monkeypatch):
    matlab = importlib.import_module("dev.tools._test_graph.languages.matlab.runner")
    root = (tmp_path / "checkout").resolve()
    package = root / "dev/tools/_test_graph/languages"
    (package / "matlab").mkdir(parents=True)
    for name in ("launch.py", "interpreted.py", "matlab/runner.py", "matlab/test_graph_matlab_runner.m"):
        shutil.copyfile(ROOT / "dev/tools/_test_graph/languages" / name, package / name)
    (root / "dev/tools/_test_graph/core").mkdir(parents=True)
    shutil.copyfile(ROOT / "dev/tools/_test_graph/core/process.py", root / "dev/tools/_test_graph/core/process.py")
    (root / "setup.m").write_text("function setup\nend\n")
    (root / "tests/matlab").mkdir(parents=True)
    (root / "tests/matlab/testPublic.m").write_text("function tests = testPublic\ntests = [];\nend\n")
    _git(root, "init", "-q")
    _git(root, "add", ".")
    _git(root, "commit", "-qm", "MATLAB fixture")
    log = tmp_path / "matlab-python.json"
    program = tmp_path / "matlab" / "bin" / "matlab"
    program.parent.mkdir(parents=True)
    program = place_program(program, f"#!{sys.executable}\n" + textwrap.dedent(f"""\
        import json, os, sys
        from pathlib import Path

        request = json.loads(Path(os.environ["CAIRN_MATLAB_GRAPH_REQUEST"]).read_text(encoding="utf-8"))
        install = Path(*Path(sys.argv[0]).parts[:-2])
        files = [dict(path=entry["path"], origin=entry["absolute"], collected=["case"],
                      outcomes=[dict(name="case", passed=True, failed=False, incomplete=False, duration=0.0, reason="", line=0)])
                 for entry in request["files"]]
        report = {{key: request[key] for key in ("protocol", "commit", "driver", "setup")}}
        report.update(matlabroot=str(install), version="26.1.0", release="R2026a",
                      architecture="fixture", files=files)
        Path(os.environ["CAIRN_MATLAB_GRAPH_REPORT"]).write_text(json.dumps(report), encoding="utf-8")
        Path({str(log)!r}).write_text(json.dumps(os.environ.get("CAIRN_PYTHON")), encoding="utf-8")
        """))
    (program.parent / ".matlab7rc.sh").write_text("")
    program = program.resolve()
    (Path(*program.parts[:-2]) / "VersionInfo.xml").write_text(
        "<version>26.1.0</version><release>R2026a</release>")
    monkeypatch.delenv("CAIRN_MATLAB", raising=False)
    monkeypatch.delenv("CAIRN_PYTHON", raising=False)
    monkeypatch.setattr(matlab, "_architecture", lambda: "fixture")
    config = {"plugins": {"matlab": {"setup": "setup.m", "tests": "tests/matlab",
                                     "canaries": ["tests/matlab/testPublic.m"]}},
              "toolFolder": "dev/tools", "testsPrefix": "tests/"}
    return matlab, root, config, program, log


def _program_record(root, **programs):
    record = root / ".git/cairn/local-env.json"
    record.parent.mkdir(exist_ok=True)
    record.write_text(json.dumps({"interpreter": sys.executable, "interpreters": {
        name: {"path": str(path), "version": "fixture"} for name, path in programs.items()}}))


def test_matlab_binds_and_passes_project_python(matlab_project, monkeypatch):
    matlab, root, config, launcher, log = matlab_project
    venv = root / ".venv"
    value = venv / "bin" / "python"
    value.parent.mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = fixture\n")
    project = place_program(value, f"#!{sys.executable}\nraise SystemExit('fixture Python must not start')\n")
    _program_record(root, matlab=launcher, python=project)
    entry = config["plugins"]["matlab"]
    paths = entry["canaries"]
    with monkeypatch.context() as overrides:
        overrides.setenv("CAIRN_PYTHON", str(project))
        assert "project_python" not in matlab.identity(root, config=config)
        assert matlab.run(root, paths, config=config)[0] == 0
        assert json.loads(log.read_text()) is None
    entry["python"] = "python"
    before = matlab.identity(root, config=config)
    assert before["project_python"]
    assert matlab.run(root, paths, config=config)[0] == 0
    assert json.loads(log.read_text()) == str(project)
    project.write_bytes(project.read_bytes() + b"\n")
    assert matlab.identity(root, config=config)["project_python"] != before["project_python"]
    acquisition = native.acquisition

    def change(*args, **kwargs):
        result = acquisition(*args, **kwargs)
        project.write_bytes(project.read_bytes() + b"\n")
        return result

    log.unlink()
    with monkeypatch.context() as changed:
        changed.setattr(native, "acquisition", change)
        with pytest.raises(ValueError):
            matlab.run(root, paths, config=config)
    assert not log.exists()
    relative = f"tools/{project.name}"
    (root / "tools").mkdir()
    shutil.copy2(project, root / relative)
    _git(root, "add", relative)
    _git(root, "commit", "-qm", "Track a project Python stand-in")
    entry["python"] = relative
    assert matlab.project_inputs(entry) == {relative}
    assert matlab.identity(root, config=config)["project_inputs"] == [relative]
    assert matlab.run(root, paths, config=config)[0] == 0
    assert json.loads(log.read_text()) == str(root / relative)


def test_matlab_launcher_from_record_override_and_stale(matlab_project, tmp_path, monkeypatch):
    matlab, root, config, launcher, log = matlab_project
    _program_record(root, matlab=launcher)
    assert matlab.identity(root, config=config)["launcher"] == str(launcher)
    missing = tmp_path / "absent-install" / "bin" / launcher.name
    assert not missing.exists()
    _program_record(root, matlab=missing)
    record = root / ".git/cairn/local-env.json"
    before = record.read_bytes()
    with pytest.raises(ValueError) as stale:
        matlab.identity(root, config=config)
    assert all(item in str(stale.value) for item in ("interpreters.matlab", "CAIRN_MATLAB"))
    assert record.read_bytes() == before and not log.exists()
    monkeypatch.setenv("CAIRN_MATLAB", str(launcher))
    assert matlab.identity(root, config=config)["launcher"] == str(launcher)


def test_matlab_refuses_link_to_recorded_launcher(matlab_project, tmp_path):
    matlab, root, config, launcher, log = matlab_project
    link = tmp_path / "linked-install" / "bin" / launcher.name
    link.parent.mkdir(parents=True)
    make_symlink(link, launcher)
    assert link.is_symlink() and link.resolve() == launcher
    _program_record(root, matlab=link)
    paths = config["plugins"]["matlab"]["canaries"]
    with pytest.raises(ValueError) as linked:
        matlab.run(root, paths, config=config)
    assert "interpreters.matlab" in str(linked.value)
    assert not log.exists()
    _program_record(root, matlab=launcher)
    assert matlab.run(root, paths, config=config)[0] == 0
    assert log.is_file()


def test_both_python_rows_refuse_a_tracked_path_reached_through_an_alias(matlab_project, tmp_path):
    matlab, root, config, launcher, _ = matlab_project
    target = tmp_path / "host" / "python"
    target.parent.mkdir()
    target = place_program(target, f"#!{sys.executable}\nraise SystemExit('fixture Python must not start')\n")
    venv = root / ".venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = fixture\n")
    program = venv / "bin" / target.name
    make_symlink(program, target)
    alias = tmp_path / "alias"
    make_symlink(alias, root, target_is_directory=True)
    shown = alias / ".venv" / "bin" / target.name
    assert shown.resolve() != shown
    _program_record(root, matlab=launcher)
    config["plugins"]["matlab"]["python"] = config["plugins"].setdefault("python", {})["python_interpreter"] = str(shown)
    assert interpreted.selected_python(config, root)["path"] == shown
    assert matlab.identity(root, config=config)["project_python"]
    _git(root, "add", "-f", program.relative_to(root).as_posix())
    with pytest.raises(ValueError):
        interpreted.selected_python(config, root)
    with pytest.raises(ValueError):
        matlab.identity(root, config=config)


def test_release_launch_uses_project_python_with_isolation(monkeypatch, tmp_path):
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    program = place_program(tmp_path / "project-python", f"#!{sys.executable}\nraise SystemExit(1)\n")
    config = graph_config.load_config(ROOT / "dev/tools")
    config["plugins"]["python"].update(python_interpreter=str(program), watched_distributions=[])
    seen = []

    def run(argv, env, cwd, limits, **options):
        if not seen:
            seen.append("probe")
            return 0, b'{"version":"3.10.1","measurement":{"roots":[],"versions":{}},"xdist":true}', b""
        seen.append((argv, env))
        return 4, b"", b""

    monkeypatch.setattr(process, "run_child", run)
    monkeypatch.setenv("PYTEST_ADDOPTS", "--foreign-option")
    assert python.start_pytest(ROOT, ["tests/test_interpreted_rows.py"], config=config, release=True) == (4, None)
    _, (argv, env) = seen
    assert argv[:4] == [str(program), "-I", "-B", "-c"] and argv.count("-B") == 1
    assert "--graph-release-launch" in argv and "no:cacheprovider" in argv and "-n" not in argv
    assert env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1" and "PYTEST_ADDOPTS" not in env
    assert "--disable-plugin-autoload" not in argv



def test_the_project_python_probe_checks_the_floor_and_pytest_before_any_test(monkeypatch, tmp_path):
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    program = place_program(tmp_path / "project-python", f"#!{sys.executable}\nraise SystemExit(1)\n")
    config = graph_config.load_config(ROOT / "dev/tools")
    config["plugins"]["python"].update(python_interpreter=str(program), watched_distributions=[])
    project = interpreted.selected_python(config, ROOT)
    good = {"version": "3.10.1", "measurement": {"roots": [], "versions": {}}, "xdist": False}
    valid = (0, json.dumps(good).encode())
    invalid = [
        (0, json.dumps({"refusal": "project Python must be at least 3.10"}).encode()),
        (0, json.dumps({"refusal": "project Python must have pytest installed"}).encode()),
        (0, json.dumps({**good, "version": "3.9.2"}).encode()),
        (1, valid[1]),
        (0, b"not a measurement"),
    ]
    seen = []
    answer = iter(item for bad in invalid for item in (bad, valid))

    def run(argv, env, cwd, limits, **options):
        seen.append((argv, limits))
        code, raw = next(answer)
        return code, raw, b""

    monkeypatch.setattr(process, "run_child", run)
    for _, raw in invalid:
        with pytest.raises(ValueError) as refusal:
            python.observe_project_python(ROOT, config, project)
        if raw == b"not a measurement":
            assert isinstance(refusal.value.__cause__, json.JSONDecodeError)
        assert python.observe_project_python(ROOT, config, project) == good
    assert len(seen) == 2 * len(invalid)
    assert all(argv[:4] == [str(program), "-I", "-B", "-c"]
               and limits == {"seconds": 30, "output": 65536}
               for argv, limits in seen)


def test_a_unit_child_gets_its_scratch_folder_and_a_failed_child_names_its_row(tmp_path, monkeypatch):
    row = ROWS["javascript"]
    unit = interpreted.Unit(SimpleNamespace(config={}, root=tmp_path), [], tmp_path, (), "stop-check")
    assert interpreted.scratch_env(unit, {"EXTRA": "1"}) == process.child_env({"TMPDIR": str(tmp_path), "EXTRA": "1"})
    assert interpreted.scratch_env(unit, {"TMPDIR": "/given"})["TMPDIR"] == "/given"
    kernel = process.paths.session_kernel()
    monkeypatch.setattr(kernel, "project_setting_variables", lambda root, *, include_unset: {"CAIRN_SETTING_X": "recorded"})
    assert interpreted.scratch_env(unit, {})["CAIRN_SETTING_X"] == "recorded"
    successful_output = b"fixture output with a report"
    answer, seen = [0, successful_output, b"end\n"], []

    def run(argv, env, cwd, limits, **options):
        seen.append((cwd, limits, options))
        return tuple(answer)

    monkeypatch.setattr(process, "run_child", run)
    assert interpreted.run_unit(row, unit, ["tool"], {}, report=True) == (0, successful_output, b"end\n")
    assert seen[0][:2] == (tmp_path, row.limits) and seen[0][2]["watch"] == "stop-check"
    missing_output = b"fixture output without a report"
    answer[:] = [0, missing_output, b""]
    with pytest.raises(ValueError) as missing:
        interpreted.run_unit(row, unit, ["tool"], {}, report=True)
    assert row.label in str(missing.value) and missing_output.decode("ascii") in str(missing.value)
    assert seen[1][2]["report"] is True

    failed_output = b"fixture output from a failed process"
    answer[:] = [3, failed_output, b"end\n"]
    with pytest.raises(ValueError) as failed:
        interpreted.run_unit(row, unit, ["tool"], {})
    assert row.label in str(failed.value) and failed_output.decode("ascii") in str(failed.value)
    assert interpreted.run_unit(row, unit, ["tool"], {}, check=False) == tuple(answer)


@pytest.fixture
def stub_repo(tmp_path, monkeypatch):
    """A committed checkout holding the shared layer, a stub program outside it and two test files."""
    root = tmp_path / "checkout"
    languages = root / "dev/tools/_test_graph/languages"
    (languages / "javascript").mkdir(parents=True)
    for name in ("launch.py", "interpreted.py"):
        shutil.copyfile(ROOT / "dev/tools/_test_graph/languages" / name, languages / name)
    (root / "dev/tools/_test_graph/core").mkdir(parents=True)
    shutil.copyfile(ROOT / "dev/tools/_test_graph/core/process.py", root / "dev/tools/_test_graph/core/process.py")
    (languages / "javascript/runner.py").write_text("# bridge\n")
    (languages / "javascript/driver.js").write_text("// driver\n")
    (root / "setup.js").write_text("// setup\n")
    (root / "tests/js").mkdir(parents=True)
    for name in ("a", "b", "c"):
        (root / f"tests/js/{name}.test.js").write_text("// test\n")
    _git(root, "init", "-q")
    _git(root, "add", ".")
    _git(root, "commit", "-qm", "fixture")
    program = tmp_path / "bin" / "stub"
    program.parent.mkdir()
    program = place_program(program, _STUB.format(python=sys.executable))
    log = tmp_path / "stub.log"
    monkeypatch.setenv("CAIRN_STUB", str(program))
    monkeypatch.setenv("STUB_LOG", str(log))
    monkeypatch.setattr(process, "HOST_ENV", process.HOST_ENV | {"STUB_LOG", "STUB_SLEEP", "STUB_FAIL"})
    monkeypatch.setattr(sys, "platform", "darwin")
    config = {"plugins": {"javascript": {"setup": "setup.js", "tests": "tests/js"}}, "testsPrefix": "tests/",
              "toolFolder": "dev/tools"}
    return root, config, log


def _stub_row(**more):
    return interpreted.Row(
        "javascript", "Stub", "CAIRN_STUB", None, ["--version"], "_test_graph/languages/javascript/runner.py",
        "_test_graph/languages/javascript/driver.js", lambda runtime: {"path": runtime["path"], "version": runtime["version"]},
        child=lambda runtime, folder, root, config, driver: (
            [runtime["path"], driver], process.child_env({"TMPDIR": str(folder)})), **more)


def _paths(*names):
    return tuple(f"tests/js/{name}.test.js" for name in names)


@pytest.mark.native("posix")
def test_each_file_gets_its_own_child_and_scratch_folder(stub_repo):
    root, config, log = stub_repo
    status, evidence = interpreted.run(_stub_row(), root, _paths("a", "b"), config=config)
    starts = [line.split() for line in log.read_text().splitlines() if line.startswith("start")]
    assert status == 0 and len(starts) == 2 and starts[0][2] != starts[1][2]
    assert list(evidence["files"]) == list(_paths("a", "b"))


def test_a_row_verify_refusal_stops_the_run_before_any_child_starts(stub_repo):
    root, config, log = stub_repo
    seen = []
    refusal = ValueError("this folder is refused")

    def refuse(checkout, paths):
        seen.append((Path(checkout), tuple(paths)))
        raise refusal

    with pytest.raises(ValueError) as caught:
        interpreted.run(_stub_row(verify=refuse), root, _paths("a"), config=config)
    assert caught.value is refusal
    assert seen == [(root.resolve(), _paths("a"))]
    assert not log.exists() or "start" not in log.read_text()


@pytest.mark.native("posix")
def test_a_one_child_row_runs_every_file_in_one_child(stub_repo):
    root, config, log = stub_repo
    interpreted.run(_stub_row(one_child=True), root, _paths("a", "b"), config=config)
    assert len([line for line in log.read_text().splitlines() if line.startswith("start")]) == 1


@pytest.mark.native("posix")
def test_parallel_files_overlap_and_a_failing_file_fails_the_run(stub_repo, monkeypatch):
    root, config, log = stub_repo
    monkeypatch.setenv("STUB_SLEEP", "1")
    monkeypatch.setenv("STUB_FAIL", "b.test")
    status, evidence = interpreted.run(_stub_row(), root, _paths("a", "b", "c"), config=config, workers=3)
    assert status == 1
    assert evidence["files"][_paths("b")[0]]["outcomes"]["case"]["failed"]
    events = [line.split() for line in log.read_text().splitlines()]
    starts = [float(event[1]) for event in events if event[0] == "start"]
    ends = [float(event[1]) for event in events if event[0] == "end"]
    assert len(starts) == len(ends) == 3
    assert max(starts) < min(ends)


@pytest.mark.native("posix")
def test_progress_reports_each_file_after_its_own_checks_and_only_for_the_approved_runtime(stub_repo):
    root, config, log = stub_repo
    row = _stub_row()
    runtime = interpreted.identity(row, root, config=config)
    reader, greens = formats.ProgressReader(), []

    def progress(folder):
        reader.read(folder)
        assert reader.header is not None
        for line in reader.take():
            found = formats.progress_file_line(line, set(_paths("a", "b")))
            greens.append(found[0] if found else None)

    interpreted.run(row, root, _paths("a", "b"), config=config, progress=progress, approved=environment.core_binding(runtime))
    assert greens == list(_paths("a", "b")) and not reader.broken
    before = log.read_bytes()
    with pytest.raises(ValueError):
        interpreted.run(row, root, _paths("a"), config=config, progress=progress, approved="0" * 64)
    with pytest.raises(ValueError):
        interpreted.run(row, root, _paths("a"), config=config, progress=progress)
    assert greens == list(_paths("a", "b")) and log.read_bytes() == before


@pytest.mark.native("posix")
def test_nothing_of_a_file_is_reported_before_its_after_check_passes(stub_repo):
    root, config, log = stub_repo
    refusal = ValueError("this file's own check failed")

    def after(root_, config_, tracked, runtime, removed):
        raise refusal

    row = _stub_row(after=after)
    runtime = interpreted.identity(row, root, config=config)
    seen = []
    with pytest.raises(ValueError) as caught:
        interpreted.run(row, root, _paths("a", "b"), config=config, approved=environment.core_binding(runtime),
                        progress=lambda folder: seen.append(folder))
    assert caught.value is refusal
    assert seen == []


@pytest.mark.native("posix")
def test_a_row_filter_hands_its_removed_lines_to_the_after_check(stub_repo):
    root, config, log = stub_repo
    got = []
    row = _stub_row(filter=lambda raw: (raw, ["kept"]), after=lambda *args: got.append(args[-1]))
    interpreted.run(row, root, _paths("a"), config=config)
    assert got == [["kept"]]


def test_the_progress_reader_refuses_lines_out_of_order(tmp_path):
    reader = formats.ProgressReader()
    (tmp_path / formats.PROGRESS_NAME).write_bytes(b'{"kind": "file"}\n')
    reader.read(tmp_path)
    assert reader.broken and reader.header is None


# ---------------------------------------------------------------------------
# The launch interface: refusals, what a stub receives, nothing saved here
# ---------------------------------------------------------------------------

_LAUNCHER = textwrap.dedent('''\
    #!{python}
    import hashlib, json, os, sys, time
    from pathlib import Path
    me = Path(sys.argv[0]).resolve()
    mode = os.environ.get("LAUNCHER_MODE", "")
    if sys.argv[1:] == ["identity"]:
        if mode == "no-identity":
            raise SystemExit(0)
        digest = "0" * 64 if mode == "wrong-hash" else hashlib.sha256(me.read_bytes()).hexdigest()
        print(json.dumps({{"name": "other" if mode == "wrong-name" else "stub", "host": "stub-host", "sha256": digest}}))
        raise SystemExit(0)
    Path(sys.argv[0] + ".record").write_text(json.dumps([sys.argv[1:], sorted(os.environ), os.getcwd()]))
    if mode == "change":
        me.write_text(me.read_text() + "# changed\\n")
    if mode == "hang":
        import subprocess
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        Path(sys.argv[0] + ".pid").write_text(str(child.pid))
        time.sleep(60)
    print("remote output")
    raise SystemExit(int(os.environ.get("LAUNCHER_EXIT", "0")))
    ''')


@pytest.fixture
def stub_launcher(tmp_path, monkeypatch):
    path = tmp_path / "host" / "stub"
    path.parent.mkdir()
    path = place_program(path, _LAUNCHER.format(python=sys.executable))
    root = tmp_path / "checkout"
    root.mkdir()
    monkeypatch.setenv("CAIRN_LAUNCHER_STUB", str(path))
    monkeypatch.setattr(process, "HOST_ENV", process.HOST_ENV | {"LAUNCHER_MODE", "LAUNCHER_EXIT"})
    return path, root, {"launchers": ["stub"]}


def _run_through(root, config, commit=COMMIT, arguments=("--files", "tests/a.py")):
    out, err = io.StringIO(), io.StringIO()
    code = launcher.run("stub", root, config, commit, list(arguments), out, err)
    return code, out.getvalue(), err.getvalue()


def test_a_stub_launcher_receives_the_commit_the_arguments_and_only_the_scrubbed_environment(stub_launcher):
    path, root, config = stub_launcher
    code, _, err = _run_through(root, config)
    argv, names, cwd = json.loads(Path(str(path) + ".record").read_text())
    assert code == 0 and argv == ["run", COMMIT, "--", "--files", "tests/a.py"]
    host_added = {"PROCESSOR_ARCHITECTURE"} if os.name == "nt" else set()
    assert set(names) <= set(process.child_env()) | host_added | {"LAUNCHER_MODE", "LAUNCHER_EXIT",
                                                                 "__CF_USER_TEXT_ENCODING", "LC_CTYPE"} and "PATH" in names
    assert Path(cwd).resolve() == root.resolve() and "remote output" in err


def test_a_launcher_exit_code_comes_back_and_nothing_is_saved_here(stub_launcher, monkeypatch):
    path, root, config = stub_launcher
    monkeypatch.setenv("LAUNCHER_EXIT", "1")
    assert _run_through(root, config)[0] == 1
    assert sorted(item.name for item in root.iterdir()) == []  # no store, record or log here


@pytest.mark.parametrize("defect", ["unlisted", "unset", "relative", "inside", "absent", "link", "plain-file",
                                    "no-identity", "wrong-name", "wrong-hash"])
def test_each_launcher_refusal_names_the_launcher(stub_launcher, monkeypatch, defect):
    path, root, config = stub_launcher
    if defect == "unlisted":
        config = {"launchers": []}
    elif defect == "unset":
        monkeypatch.delenv("CAIRN_LAUNCHER_STUB")
    elif defect == "relative":
        monkeypatch.setenv("CAIRN_LAUNCHER_STUB", "host/stub")
    elif defect == "inside":
        inside = root / "stub"
        shutil.copyfile(path, inside)
        inside.chmod(0o755)
        monkeypatch.setenv("CAIRN_LAUNCHER_STUB", str(inside))
    elif defect == "absent":
        path.unlink()
    elif defect == "link":
        link = path.with_name("link")
        make_symlink(link, path)
        monkeypatch.setenv("CAIRN_LAUNCHER_STUB", str(link))
    elif defect == "plain-file":
        if os.name == "nt":
            path.write_bytes(b"not an executable")
        else:
            path.chmod(0o644)
    else:
        monkeypatch.setenv("LAUNCHER_MODE", defect)
    with pytest.raises(ValueError):
        _run_through(root, config)
    assert not Path(str(path) + ".record").exists()  # a refused launcher never ran the command


@pytest.mark.native("posix")
def test_a_launcher_that_changes_while_it_runs_gives_no_pass(stub_launcher, monkeypatch):
    path, root, config = stub_launcher
    monkeypatch.setenv("LAUNCHER_MODE", "change")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        _run_through(root, config)
    assert Path(str(path) + ".record").is_file()
    assert path.read_bytes() == before + b"# changed\n"


@pytest.mark.native("posix")
def test_a_timed_out_launcher_leaves_no_process(stub_launcher, monkeypatch):
    path, root, config = stub_launcher
    monkeypatch.setenv("LAUNCHER_MODE", "hang")
    monkeypatch.setattr(launcher, "_LIMITS", {"seconds": 1, "output": 1 << 20})
    with pytest.raises(ValueError):
        _run_through(root, config)
    pid = int(Path(str(path) + ".pid").read_text())
    for _ in range(60):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_the_launcher_names_must_be_plain_and_unique():
    config = {"launchers": ["a"]}
    for bad in ("../x", "a b", "", "x" * 41):
        with pytest.raises(ValueError):
            launcher.resolve(bad, ROOT, config)
    table = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["test_graph"]
    with pytest.raises(ValueError):
        graph_config.validate_table({**table, "launchers": ["cairn-remote", "cairn-remote"]})
    graph_config.validate_table({**table, "launchers": ["cairn-remote"]})


def test_forwarded_arguments_repeat_the_run_command_line():
    parser = importlib.import_module("dev.tools._test_graph.core.cli")._build_parser()
    args = parser.parse_args(["run", "--files", "tests/a.py", "tests/b.py", "-n", "2", "--retry", "--launcher", "x"])
    assert launcher.forwarded(args) == ["--retry", "-n", "2", "--files", "tests/a.py", "tests/b.py"]


# ---------------------------------------------------------------------------
# Cairn's launcher: the remote half on a local repository, and the local half with ssh stubbed
# ---------------------------------------------------------------------------


@pytest.fixture
def remote(tmp_path, monkeypatch):
    """A repository standing for the host's checkout, a second commit in a bundle, and the bundle path."""
    source = tmp_path / "source"
    source.mkdir()
    _git(source, "init", "-q")
    (source / "tracked.txt").write_text("one\n")
    _git(source, "add", ".")
    _git(source, "commit", "-qm", "one")
    first = _git(source, "rev-parse", "HEAD").stdout.strip()
    (source / "tracked.txt").write_text("two\n")
    _git(source, "commit", "-qam", "two")
    second = _git(source, "rev-parse", "HEAD").stdout.strip()
    ref = f"refs/cairn-launch/{second}"
    _git(source, "update-ref", ref, second)
    bundle = tmp_path / "request.bundle"
    _git(source, "bundle", "create", str(bundle), ref)
    host = tmp_path / "host"
    _git(tmp_path, "clone", "-q", str(source), str(host))
    _git(host, "reset", "-q", "--hard", first)  # the host's checkout is at the first commit
    monkeypatch.chdir(host)
    read_fd, write_fd = os.pipe()
    with os.fdopen(read_fd, "rb") as input_reader, os.fdopen(write_fd, "wb") as input_writer:
        monkeypatch.setattr(sys, "stdin", input_reader)
        yield SimpleNamespace(host=host, bundle=bundle, first=first, second=second,
                              root=tmp_path / "private", input_writer=input_writer)


def _launch(remote, command, **more):
    remote.root.mkdir(exist_ok=True)
    digest = hashlib.sha256(remote.bundle.read_bytes()).hexdigest()
    return remote_tool.launch_here([str(remote.bundle), remote.second, digest, "--", *command], remote.root, **more)


def test_the_remote_half_runs_the_command_in_a_worktree_of_the_requested_commit(remote):
    check = "import pathlib, sys; sys.exit(0 if pathlib.Path('tracked.txt').read_text() == 'two\\n' else 5)"
    assert _launch(remote, [sys.executable, "-c", check]) == 0
    assert not (remote.root / "work").exists()
    assert _git(remote.host, "worktree", "list").stdout.strip().count("\n") == 0


def test_a_command_that_changes_the_worktree_gives_no_pass(remote):
    change = "from pathlib import Path; Path('tracked.txt').write_text('changed\\n')"
    assert _launch(remote, [sys.executable, "-c", change]) == 3


def test_a_head_that_is_not_the_requested_commit_gives_no_pass(remote, monkeypatch):
    monkeypatch.setattr(remote_tool, "_unchanged", lambda work, commit: False)
    assert _launch(remote, [sys.executable, "-c", "pass"]) == 3


def test_a_commit_the_bundle_does_not_hold_gives_no_pass(remote):
    remote.second = remote.first  # the bundle names only the second commit's ref
    assert _launch(remote, [sys.executable, "-c", "pass"]) == 3


def test_a_closed_standard_input_ends_the_commands_process_group(remote):
    timer = threading.Timer(1.0, remote.input_writer.close)
    timer.start()
    try:
        started = time.monotonic()
        code = _launch(remote, [sys.executable, "-c", "import time; time.sleep(60)"])
        assert code != 0 and time.monotonic() - started < 20
    finally:
        timer.cancel()
        timer.join()


def test_the_time_limit_ends_the_command(remote):
    code = _launch(remote, [sys.executable, "-c", "import time; time.sleep(60)"], seconds=0.5)
    assert code != 0


def test_a_bundle_whose_hash_differs_from_the_one_sent_gives_no_pass(remote):
    assert remote_tool.launch_here(["bundle", "not-a-commit", "0" * 64, "--", "x"], remote.root) == 2
    assert remote_tool.launch_here(["bundle", remote.second, "0" * 64, "x"], remote.root) == 2
    words = [str(remote.bundle), remote.second, "0" * 64, "--", sys.executable, "-c", "pass"]
    assert remote_tool.launch_here(words, remote.root) == 3


def test_the_payload_route_hands_the_launch_the_same_words_and_a_private_temp(monkeypatch, tmp_path):
    words = ["/remote/request.bundle", COMMIT, "--", "python", "dev/tools/test_graph.py", "run", "--files", "t.py"]
    seen = []
    monkeypatch.setattr(remote_tool, "launch_here", lambda received, root, *, env: seen.append((received, root, env)) or 0)
    (tmp_path / "scratch").mkdir()
    (tmp_path / "checkout").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "scratch"))
    monkeypatch.chdir(tmp_path / "checkout")
    payload = base64.urlsafe_b64encode(json.dumps(["launch", words]).encode("ascii")).decode("ascii")
    assert remote_tool.main(["_run_here", payload]) == 0
    received, root, env = seen[0]
    assert received == words and env["TMPDIR"] == str(root) and root.parent == (tmp_path / "scratch").resolve()


def test_the_local_half_sends_the_graph_command_only_through_the_payload_route(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "x").write_text("x")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "x")
    commit = _git(repo, "rev-parse", "HEAD").stdout.strip()
    monkeypatch.chdir(repo)
    host = {"ssh": "vm", "os": "posix", "checkout": "/home/c/cairn", "transfer": "/home/c/Transfer",
            "python": "/home/c/py", "launcher": True}
    monkeypatch.setattr(remote_tool, "__file__", str(tmp_path / "cairn-remote-linux"))
    monkeypatch.setattr(remote_tool, "load_hosts", lambda path=None: {"linux": host, "other": {**host, "ssh": "other", "launcher": False}})
    sent, digests = [], []
    real_run, real_popen = subprocess.run, subprocess.Popen

    def run(argv, **options):
        if argv[0] == "scp":
            digests.append(hashlib.sha256(Path(argv[-2]).read_bytes()).hexdigest())
            return subprocess.CompletedProcess(argv, 0)
        return real_run(argv, **options)

    class Child:
        stdin = io.BytesIO()

        def wait(self):
            return 7

    def popen(argv, **options):
        if argv[0] != "ssh":
            return real_popen(argv, **options)
        sent.append(argv)
        return Child()

    monkeypatch.setattr(remote_tool.subprocess, "run", run)
    monkeypatch.setattr(remote_tool.subprocess, "Popen", popen)
    code = remote_tool.launch(commit, ["--files", "tests/a & b.py", "$(x)"])
    line = sent[0][-1]
    payload = line.rsplit(" ", 1)[1]
    route, words = json.loads(base64.urlsafe_b64decode(payload))
    assert code == 7 and route == "launch" and words[1] == commit and words[2] == digests[0] and words[3] == "--"
    assert sent[0][-2] == "vm"
    assert words[4:] == ["/home/c/py", "dev/tools/test_graph.py", "run", "--files", "tests/a & b.py", "$(x)"]
    assert "a & b" not in line and "$(x)" not in line  # the arguments travel inside the encoded payload only
    assert not _git(repo, "for-each-ref", "refs/cairn-launch").stdout  # the temporary ref is gone


def test_the_launcher_answers_its_name_host_and_file_hash(monkeypatch):
    host = {"ssh": "vm", "os": "posix", "checkout": "c", "transfer": "t", "python": "p"}
    monkeypatch.setattr(remote_tool, "load_hosts", lambda path=None: {"one": host})
    answer = remote_tool.identity()
    assert answer == {"name": "cairn-remote", "host": "vm",
                      "sha256": hashlib.sha256(Path(remote_tool.__file__).read_bytes()).hexdigest()}
    monkeypatch.setattr(remote_tool, "load_hosts", lambda path=None: {"one": host, "two": host})
    with pytest.raises(ValueError):
        remote_tool.identity()


@pytest.mark.parametrize("name, marked, expected", [
    ("cairn-remote", "one", "vm-one"),
    ("cairn-remote-two", None, "vm-two"),
    ("cairn-remote-two", "two", "vm-two"),
    ("cairn-remote-missing", None, None),
    ("cairn-remote", None, None),
    ("cairn-remote-two", "one", None),
])
def test_launcher_identity_selects_named_or_marked_host(tmp_path, monkeypatch, name, marked, expected):
    copy = tmp_path / name
    copy.write_bytes(Path(remote_tool.__file__).read_bytes())
    hosts = {key: {"ssh": f"vm-{key}", "os": "posix", "checkout": "c", "transfer": "t", "python": "p"}
             for key in ("one", "two")}
    if marked:
        hosts[marked]["launcher"] = True
    monkeypatch.setattr(remote_tool, "__file__", str(copy))
    monkeypatch.setattr(remote_tool, "load_hosts", lambda path=None: hosts)
    if expected is None:
        with pytest.raises(ValueError):
            remote_tool.identity()
    else:
        assert remote_tool.identity() == {"name": name, "host": expected,
                                           "sha256": hashlib.sha256(copy.read_bytes()).hexdigest()}


# ---------------------------------------------------------------------------
# Python is a row: the shared identity and checks, its own execute
# ---------------------------------------------------------------------------


def _python_row(**more):
    """The Python row, bound to the stub checkout's committed files and given its own ``execute``."""
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    return dataclasses.replace(python.ROW, bridge="_test_graph/languages/javascript/runner.py", **more)


def test_python_is_a_row_with_the_shared_identity_and_its_own_run(stub_repo):
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    assert interpreted.rows()["python"] is python.ROW
    assert set(python.identity(ROOT, config={"toolFolder": "dev/tools"})) == {
        "launch_sha256", "process_sha256", "bridge_sha256", "interpreted_sha256", "settings", "pytest", "stamp"}
    root, _, _ = stub_repo
    seen = {}

    def execute(unit):
        seen.update(files=[name for name, _ in unit.files], options=unit.options, root=unit.launch.root)
        return 0, {"plugin": "x"}

    config = {"toolFolder": "dev/tools"}
    result = interpreted.run(_python_row(execute=execute), root, list(_paths("a", "b")), config=config, workers=3,
                             mark="m")
    assert result == (0, {"plugin": "x"})
    assert seen["files"] == list(_paths("a", "b")) and seen["root"] == root.resolve()
    assert seen["options"]["workers"] == 3 and seen["options"]["mark"] == "m" and seen["options"]["progress"] is None


def test_a_python_graph_run_refuses_an_uncommitted_test_edit_and_never_starts_pytest(stub_repo):
    root, _, _ = stub_repo
    started = []
    row = _python_row(execute=lambda unit: started.append(unit) or (0, {}))
    config = {"toolFolder": "dev/tools"}
    tracked = root / _paths("a")[0]
    before = tracked.read_bytes()
    tracked.write_text("// an edit nobody committed\n")
    with pytest.raises(ValueError):
        interpreted.run(row, root, list(_paths("a")), config=config)
    (root / "tests/js/new.test.js").write_text("// untracked\n")
    with pytest.raises(ValueError):
        interpreted.run(row, root, ["tests/js/new.test.js"], config=config)
    assert started == []
    tracked.write_bytes(before)
    assert interpreted.run(row, root, list(_paths("a")), config=config)[0] == 0
    assert len(started) == 1


def test_a_row_with_its_own_report_gives_no_pass_when_its_identity_changes_during_the_run(stub_repo, monkeypatch):
    root, _, _ = stub_repo
    row = _python_row(execute=lambda unit: (0, {}))
    config = {"toolFolder": "dev/tools"}
    real = interpreted.identity(row, root, config=config)
    assert interpreted.run(row, root, list(_paths("a")), config=config)[0] == 0
    measured = []

    def change_on_second_measurement(row, path, *, config):
        measured.append(path)
        return real if len(measured) == 1 else {**real, "later": "1"}

    monkeypatch.setattr(interpreted, "identity", change_on_second_measurement)
    with pytest.raises(ValueError):
        interpreted.run(row, root, list(_paths("a")), config=config)
    assert measured == [root.resolve(), root.resolve()]


def test_a_launcher_with_the_release_spot_check_is_refused_not_dropped():
    cli = importlib.import_module("dev.tools._test_graph.core.cli")
    out, err = io.StringIO(), io.StringIO()
    assert cli.main(["run", "--release-spot-check", "--launcher", "cairn-remote"], out, err) == 2
    assert "usage: --release-spot-check" in err.getvalue()
