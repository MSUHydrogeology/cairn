# SPDX-License-Identifier: MIT
"""The reference CLI's logic with no toolchain: the command file, refusals, step order, in-place updates and labels.

Guards:
- reference-model/reference_cli.py
- reference-model/build_engine.py
- reference-model/commands.json
- reference-model/c/build.json
- reference-model/cpp/build.json
- reference-model/fortran/build.json
- reference-model/java/build.json
- reference-model/javascript/build.json
- reference-model/julia/build.json
- reference-model/matlab/build.json
- reference-model/python/build.json
- reference-model/r/build.json
- reference-model/rust/build.json
- dev/tools/test_graph.py

Whole-file guard reasons:
reference-model/reference_cli.py — computed-load
reference-model/build_engine.py — computed-load
reference-model/commands.json — document
reference-model/c/build.json — document
reference-model/cpp/build.json — document
reference-model/fortran/build.json — document
reference-model/java/build.json — document
reference-model/javascript/build.json — document
reference-model/julia/build.json — document
reference-model/matlab/build.json — document
reference-model/python/build.json — document
reference-model/r/build.json — document
reference-model/rust/build.json — document
dev/tools/test_graph.py — program

Edits to the top-level CLI, build engine or commands.json select this test file. Changes to the nested
build.json files invalidate its saved result without selecting the file. Each model runs its own tests.
"""

import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
spec = importlib.util.spec_from_file_location("reference_cli", ROOT / "reference-model/reference_cli.py")
cli = importlib.util.module_from_spec(spec)
sys.modules["reference_cli"] = cli
spec.loader.exec_module(cli)

layer = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="the reference CLI runs on the Mac only")

TOOL_HOSTS = {"CAIRN_CC": "cc", "CAIRN_CXX": "c++", "CAIRN_FC": "gfortran", "CAIRN_NODE": "node", "CAIRN_JULIA": "julia",
              "CAIRN_R": "Rscript", "CAIRN_CARGO": "cargo", "CAIRN_RUSTC": "rustc"}


def _git(path, *args):
    return cli.git(path, *args).decode()


def _plant(root: Path, name: str) -> Path:
    program = root / name
    program.parent.mkdir(parents=True, exist_ok=True)
    program.write_text("#!/bin/sh\necho planted 1.0\n", encoding="utf-8")
    program.chmod(0o755)
    return program


def _repo(path: Path, files: dict) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    cli.git(path, "init", "-q")
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text, encoding="utf-8")
    cli.git(path, "add", "--all")
    cli.git(path, "commit", "-qm", "files")
    return path


def _run_repo(tmp_path, language="c", spec=None):
    folder = tmp_path / "runs"
    folder.mkdir(exist_ok=True)
    if not (folder / language).exists():
        _repo(folder / language, {"cases/demo.json": "{}", "cases/benchmark.json": "{}",
                                  "build.json": json.dumps(spec or {})})
    return folder


@pytest.fixture(autouse=True)
def _mac(monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(cli.Values, "_python", lambda self: sys.executable)  # the venv is the build test's business


def _commands(**actions):
    return cli.check_commands({"c": actions}, compiled=("c",))


def _go(tmp_path, commands, action="run", language="c", spec=None, **options):
    log, stream = io.StringIO(), io.BytesIO()
    folder = _run_repo(tmp_path, language, spec)
    cli.run_action(commands, language, action, folder=folder, source=tmp_path / "no-cairn", log=log, stream=stream,
                   **options)
    return folder / language, stream.getvalue().decode()


def _script(code):
    return {"argv": ["{python}", "-c", code]}


# (a) the real command file --------------------------------------------------------------------------------------


def test_every_entry_resolves_with_planted_tools(tmp_path, monkeypatch):
    commands = cli.load_commands()
    assert set(commands) == set(cli.LANGUAGES)
    assert not any("build" in actions for actions in commands.values())
    assert all({"run", "plot", "test", "benchmark"} <= set(actions) for actions in commands.values())
    bin_folder = tmp_path / "bin"
    for env, name in TOOL_HOSTS.items():
        monkeypatch.setenv(env, str(_plant(bin_folder, name)))
    monkeypatch.setenv("CAIRN_MATLAB", str(_plant(tmp_path / "matlab-root", "bin/matlab")))
    monkeypatch.setattr(cli.build, "_sdk", lambda: {"path": "/sdk", "version": "1"})
    monkeypatch.setattr(cli.build, "_jdk", lambda root: {"java": {"path": "/jdk/bin/java"}, "javac": {"path": "/jdk/bin/javac"}})
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for language, actions in commands.items():
        folder = tmp_path / language
        project = _repo(folder / language, {"cases/demo.json": "{}"})
        for store in ("python", "julia", "rust", "r"):
            (folder / "packages" / store).mkdir(parents=True, exist_ok=True)
        spec = cli.load_spec(language, cli.HERE / language)
        assert spec.data or language in ("javascript", "matlab")
        (folder / "packages" / "java").mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(cli.engine, "provide", lambda spec, language, folder, name: f"/provided/{name}")
        actions = {**actions, "build": [*spec.setup, *spec.compile]}
        for steps in actions.values():
            for step in steps:
                for word in step["argv"]:
                    for name, argument in cli._names(word):
                        if name == "files":
                            pattern = argument.split(":")[1]
                            made = project / argument.split(":")[0] / pattern.replace("*", "x")
                            made.parent.mkdir(parents=True, exist_ok=True)
                            made.write_text("x", encoding="utf-8")
                            cli.git(project, "add", "--all")
        values = cli.Values(project, language, folder=folder, source=tmp_path / "no-cairn", root=checkout,
                            out=project / "out", case="demo.json", revision="abc1234", hardware="Test CPU", spec=spec)
        for steps in actions.values():
            for step in steps:
                for word in (*step["argv"], *step["env"].values()):
                    expanded = values.expand(word)
                    assert expanded and all(isinstance(part, str) and "{" not in part for part in expanded)


# (b) refusals ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("step, language, corrected", [
    ({"argv": ["/usr/bin/cc", "x"]}, "c", {"argv": ["{cc}", "x"]}),
    ({"argv": ["{nope}", "x"]}, "c", {"argv": ["{cc}", "x"]}),
    ({"argv": ["{python}", "{nope}"]}, "c", {"argv": ["{python}", "literal"]}),
    ({"argv": ["{python}", "-I{cflags}"]}, "c", {"argv": ["{python}", "-I", "{cflags}"]}),
    ({"argv": ["{python}", "{files:tests}"]}, "c", {"argv": ["{python}", "{files:tests:*.py}"]}),
    ({"argv": ["{python}"], "env": {"PATH": "/tmp"}}, "c", {"argv": ["{python}"], "env": {"K": "/tmp"}}),
    ({"argv": ["{python}"], "env": {"HOME": "/tmp"}}, "c", {"argv": ["{python}"], "env": {"K": "/tmp"}}),
    ({"argv": ["{python}"], "cwd": "../x"}, "c", {"argv": ["{python}"], "cwd": "x"}),
    ({"argv": ["{python}"], "env": {"RUSTC": "{rustc}"}}, "rust",
     {"argv": ["{python}"], "env": {"CARGO_NET_OFFLINE": "true", "RUSTC": "{rustc}"}}),
    ({"argv": ["{python}"], "env": {"CARGO_NET_OFFLINE": "true"}}, "rust",
     {"argv": ["{python}"], "env": {"CARGO_NET_OFFLINE": "true", "RUSTC": "{rustc}"}}),
    ({"argv": ["{julia}", "x"], "env": {}}, "julia",
     {"argv": ["{julia}", "x"], "env": {"JULIA_PKG_OFFLINE": "true"}}),
    ({"argv": ["{app}", "run"]}, "python", {"argv": ["{python}", "run"]}),
    ({"argv": ["{python}", "{app}"]}, "python", {"argv": ["{python}", "literal"]}),
])
def test_command_file_refusals(step, language, corrected):
    with pytest.raises(ValueError):
        cli.check_commands({language: {"run": [step]}})
    accepted, = cli.check_commands({language: {"run": [corrected]}})[language]["run"]
    assert accepted["argv"] == corrected["argv"]


def test_app_is_allowed_with_a_compile_list_and_build_belongs_to_the_spec():
    cli.check_commands({"c": {"run": [{"argv": ["{app}", "run"]}]}}, compiled=("c",))
    with pytest.raises(ValueError) as refusal:
        cli.check_commands({"c": {"build": [_script("pass")]}}, compiled=("c",))
    assert "build.json" in str(refusal.value)


def test_unknown_language_or_action_is_refused():
    with pytest.raises(ValueError):
        cli.check_commands({"cobol": {"run": [_script("pass")]}})
    with pytest.raises(ValueError):
        cli.check_commands({"c": {"deploy": [_script("pass")]}})


def test_tool_inside_the_checkout_is_refused(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    monkeypatch.setenv("CAIRN_NODE", str(_plant(checkout, "tools/node")))
    project = _repo(tmp_path / "runs" / "javascript", {"cases/demo.json": "{}"})
    values = cli.Values(project, "javascript", folder=tmp_path / "runs", source=checkout, root=checkout,
                        out=project / "out", case="demo.json", revision="r1", hardware="h")
    with pytest.raises(ValueError) as refusal:
        values.get("node")
    assert "CAIRN_NODE" in str(refusal.value)
    outside = _plant(tmp_path / "host", "node")
    monkeypatch.setenv("CAIRN_NODE", str(outside))
    assert cli.Values(project, "javascript", folder=tmp_path / "runs", source=checkout, root=checkout,
                      out=project / "out", case="demo.json", revision="r1", hardware="h").get("node") == str(outside.resolve())


def test_missing_or_inside_modeling_folder_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(cli.RUN_ENV, raising=False)
    with pytest.raises(ValueError) as refusal:
        cli.modeling_folder(tmp_path)
    assert "environment set" in str(refusal.value) and "folders run" in str(refusal.value)
    monkeypatch.setenv(cli.RUN_ENV, str(tmp_path / "absent"))
    with pytest.raises(ValueError):
        cli.modeling_folder(tmp_path)
    inside = tmp_path / "checkout" / "runs"
    (inside / cli.FOLDER_NAME).mkdir(parents=True)
    monkeypatch.setenv(cli.RUN_ENV, str(inside))
    with pytest.raises(ValueError):
        cli.modeling_folder(tmp_path / "checkout")
    (tmp_path / cli.FOLDER_NAME).mkdir()
    monkeypatch.setenv(cli.RUN_ENV, str(tmp_path))
    assert cli.modeling_folder(tmp_path / "elsewhere") == (tmp_path / cli.FOLDER_NAME).resolve()


def test_host_other_than_the_mac_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    log = io.StringIO()
    code = cli.main(["c", "run"], commands=_commands(run=[_script("pass")]), folder=tmp_path, log=log)
    assert code == 2 and "Mac" in log.getvalue()


def test_out_outside_the_run_repository_is_refused(tmp_path):
    commands = _commands(run=[_script("open('ran','w')")])
    project = _run_repo(tmp_path) / "c"
    exclude = project / ".git/info/exclude"
    before = exclude.read_bytes()
    for out in (tmp_path / "elsewhere", tmp_path / "runs" / "c", tmp_path / "runs" / "c" / ".git" / "x"):
        with pytest.raises(ValueError):
            _go(tmp_path, commands, out=str(out))
        assert exclude.read_bytes() == before and not (project / "ran").exists()
        if out != project:
            assert not out.exists()
    _go(tmp_path, commands, out=str(tmp_path / "runs" / "c" / "mine"))
    assert (tmp_path / "runs" / "c" / "mine").is_dir()
    assert "/mine/" in (tmp_path / "runs" / "c" / ".git" / "info" / "exclude").read_text(encoding="utf-8")


def test_out_and_case_settings_reach_the_step(tmp_path):
    commands = _commands(run=[{"argv": ["{python}", "-c", "import os;print('SAW', os.environ['K'])"],
                               "env": {"K": "{out}|{case}"}}])
    project, text = _go(tmp_path, commands)
    assert f"SAW {project.resolve() / 'out'}|{project.resolve() / 'cases/demo.json'}" in text
    with pytest.raises(ValueError) as refusal:
        _go(tmp_path, commands, case="../x.json")
    assert "../x.json" in str(refusal.value)
    with pytest.raises(ValueError) as refusal:
        _go(tmp_path, commands, case="missing.json")
    assert "cases/missing.json" in str(refusal.value)


# (c) step order -------------------------------------------------------------------------------------------------


def test_a_failing_step_stops_the_rest(tmp_path, monkeypatch):
    commands = _commands(run=[_script("open('one','w')"), _script("raise SystemExit(3)"), _script("open('three','w')")])
    child = process.run_child
    codes = []

    def record(*args, **kwargs):
        result = child(*args, **kwargs)
        codes.append(result[0])
        return result

    monkeypatch.setattr(process, "run_child", record)
    with pytest.raises(ValueError):
        _go(tmp_path, commands)
    assert codes == [0, 3]
    assert (tmp_path / "runs/c/one").is_file() and not (tmp_path / "runs/c/three").exists()


def test_a_failed_build_stops_the_action(tmp_path, monkeypatch):
    commands = _commands(run=[_script("open('ran','w')")])
    child = process.run_child
    codes = []

    def record(*args, **kwargs):
        result = child(*args, **kwargs)
        codes.append(result[0])
        return result

    monkeypatch.setattr(process, "run_child", record)
    with pytest.raises(ValueError):
        _go(tmp_path, commands, spec={"compile": [_script("raise SystemExit(1)")]})
    assert codes == [1]
    assert not (tmp_path / "runs/c/ran").exists()


# (d) --all ------------------------------------------------------------------------------------------------------


def test_all_continues_past_a_failure_and_exits_nonzero(tmp_path):
    commands = {language: {"run": [_script(f"open('ran-{language}','w')" if language != "matlab" else "raise SystemExit(2)")]}
                for language in cli.LANGUAGES}
    folder = tmp_path / "runs"
    folder.mkdir()
    for language in cli.LANGUAGES:
        _repo(folder / language, {"cases/demo.json": "{}", "build.json": "{}"})
    log = io.StringIO()
    code = cli.main(["--all", "run"], commands=commands, folder=folder, source=tmp_path / "no-cairn", log=log,
                   stream=io.BytesIO())
    assert code == 1
    assert "matlab      run: FAILED" in log.getvalue()
    assert all((folder / language / f"ran-{language}").is_file() for language in cli.LANGUAGES if language != "matlab")
    assert cli.main(["--all", "run"], commands={**commands, "matlab": {"run": [_script("pass")]}}, folder=folder,
                    source=tmp_path / "no-cairn", log=io.StringIO(), stream=io.BytesIO()) == 0


# (e) build ------------------------------------------------------------------------------------------------------


def test_build_runs_once_per_output_folder_and_on_request(tmp_path):
    commands = _commands(run=[_script("pass")], test=[_script("pass")])
    spec = {"compile": [_script("open('built','a').write('x')")]}
    _go(tmp_path, commands, spec=spec)
    _go(tmp_path, commands, spec=spec)
    built = tmp_path / "runs/c/built"
    assert built.read_text(encoding="utf-8") == "x"
    _go(tmp_path, commands, action="build", spec=spec)
    assert built.read_text(encoding="utf-8") == "xx"
    _go(tmp_path, commands, out=str(tmp_path / "runs/c/other"), spec=spec)
    assert built.read_text(encoding="utf-8") == "xxx"
    _go(tmp_path, commands, action="test", out=str(tmp_path / "runs/c/third"), spec=spec)  # test builds first too
    assert built.read_text(encoding="utf-8") == "xxxx"


def test_build_with_no_list_succeeds_without_running_other_steps(tmp_path):
    folder = tmp_path / "runs"
    folder.mkdir()
    _repo(folder / "python", {"cases/demo.json": "{}", "build.json": "{}"})
    log = io.StringIO()
    commands = cli.check_commands({"python": {"run": [_script("raise SystemExit(9)")]}})
    assert cli.main(["python", "build"], commands=commands, folder=folder, source=tmp_path / "no-cairn", log=log) == 0
    assert "python" in log.getvalue()
    assert not (folder / "python/out/.built").exists()
    for language in cli.LANGUAGES:
        if not (folder / language).exists():
            _repo(folder / language, {"cases/demo.json": "{}", "build.json": "{}"})
    assert cli.main(["--all", "build"], commands=commands, folder=folder, source=tmp_path / "no-cairn", log=io.StringIO()) == 0


# (f) test -------------------------------------------------------------------------------------------------------


def test_test_passes_maintainer_approved_only_when_given(tmp_path):
    commands = _commands(test=[_script("import sys;print('ARGS', sys.argv[1:])")])
    _, text = _go(tmp_path, commands, action="test")
    assert "ARGS []" in text
    _, text = _go(tmp_path, commands, action="test", approved=6)
    assert "ARGS ['--maintainer-approved', '6']" in text
    run = _commands(run=[_script("open('ran','w')")])
    with pytest.raises(ValueError):
        _go(tmp_path, run, action="run", approved=6)
    project = tmp_path / "runs/c"
    assert not (project / "ran").exists()
    _go(tmp_path, run, action="run")
    assert (project / "ran").is_file()


def test_test_gets_the_hosts_graph_settings_and_run_gets_none(tmp_path, monkeypatch):
    monkeypatch.setenv("CAIRN_NODE", "/opt/x/node")
    step = _script("import os;print('NODE', os.environ.get('CAIRN_NODE'))")
    commands = _commands(test=[step], run=[step])
    assert "NODE /opt/x/node" in _go(tmp_path, commands, action="test")[1]
    assert "NODE None" in _go(tmp_path, commands, action="run")[1]


# (g) the run repository -----------------------------------------------------------------------------------------


def test_exported_repository_excludes_out_and_the_graph_accepts_it(tmp_path):
    folder = tmp_path / "runs"
    folder.mkdir()
    revision = cli.cairn_revision(ROOT, "python", full=True)
    project = cli.prepare(ROOT, revision, "python", folder)
    assert project == folder / "python" and _git(project, "config", "--get", cli.RECORD).strip() == revision
    cli._exclude(project, "out")
    cli._exclude(project, "out")
    (project / "out").mkdir()
    (project / "out" / "heads.csv").write_text("x", encoding="utf-8")
    assert (project / ".git/info/exclude").read_text(encoding="utf-8").count("/out/") == 1
    assert _git(project, "status", "--porcelain").strip() == ""
    assert not any(path.name.startswith(".python-new") for path in folder.iterdir())
    result = subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "status"], cwd=project, capture_output=True,
                            env=process.child_env(), check=False)
    # A fresh export has recorded nothing: status reads the repository and reports an empty graph (exit 3).
    assert result.returncode == 3, result.stdout + result.stderr
    assert not (project / ".git/test-graph").exists()


def _source(tmp_path):
    return _repo(tmp_path / "cairn", {"reference-model/python/src/a.py": "one\n", "reference-model/python/src/old.txt": "gone\n",
                                       "reference-model/python/pyproject.toml": "[x]\n", "reference-model/cases/demo.json": "{}",
                                       "reference-model/SPEC.md": "spec\n", "other.txt": "x",
                                       "dev/tools/test_graph.py": "graph two\n", "dev/tools/tool_startup.py": "r\n",
                                       "dev/tools/_bounded/inspection.py": "inspection\n",
                                       "dev/tools/_git_read/__init__.py": "git reader\n",
                                       "dev/tools/_test_graph/core.py": "core two\n",
                                       "dev/tools/_source_analysis/scan.py": "source reader\n",
                                       "dev/tools/_session/kernel.py": "kernel\n"})


def test_existing_repository_is_updated_in_place(tmp_path):
    source = _source(tmp_path)
    first = cli.cairn_revision(source, "python", full=True)
    folder = tmp_path / "runs"
    folder.mkdir()
    work = tmp_path / "w"
    work.mkdir()
    tree = cli._tree(source, first, "python", work)
    project = _repo(folder / "python", {name: (tree / name).read_text(encoding="utf-8") for name in cli._files(tree)})
    (project / "dev/tools").mkdir(parents=True)
    (project / "dev/tools/test_graph.py").write_text("graph\n", encoding="utf-8")
    cli.git(project, "add", "--all")
    cli.git(project, "commit", "-qm", "graph tools")
    before = _git(project, "rev-list", "--count", "HEAD").strip()
    (source / "reference-model/python/src/a.py").write_text("two\n", encoding="utf-8")
    (source / "reference-model/python/new.txt").write_text("new\n", encoding="utf-8")
    cli.git(source, "rm", "-q", "reference-model/python/src/old.txt")
    cli.git(source, "add", "--all")
    cli.git(source, "commit", "-qm", "model change")
    second = cli.cairn_revision(source, "python", full=True)
    # a repository with uncommitted changes is refused and left as it is
    (project / "src/a.py").write_text("hand edit\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cli.prepare(source, second, "python", folder)
    assert _git(project, "rev-list", "--count", "HEAD").strip() == before
    assert not (project / "new.txt").exists()
    assert (project / "src/a.py").read_text(encoding="utf-8") == "hand edit\n"
    cli.git(project, "checkout", "--", "src/a.py")
    assert cli.prepare(source, second, "python", folder) == project
    assert (project / "src/a.py").read_text(encoding="utf-8") == "two\n"
    assert (project / "new.txt").is_file() and not (project / "src/old.txt").exists()
    assert (project / "dev/tools/test_graph.py").is_file()
    assert _git(project, "rev-list", "--count", "HEAD").strip() == str(int(before) + 1)
    assert _git(project, "config", "--get", cli.RECORD).strip() == second
    cli.prepare(source, second, "python", folder)
    assert _git(project, "rev-list", "--count", "HEAD").strip() == str(int(before) + 1)
    assert _git(project, "status", "--porcelain").strip() == ""


# (h) the revision label -----------------------------------------------------------------------------------------


def test_uncommitted_copy_or_cases_refuse_every_action_and_name_the_files(tmp_path):
    source = _source(tmp_path)
    assert "-dirty" not in cli.cairn_revision(source, "python")
    cli.refuse_uncommitted(source, "python")
    (source / "other.txt").write_text("changed", encoding="utf-8")
    cli.refuse_uncommitted(source, "python")
    (source / "reference-model/python/src/a.py").write_text("edited\n", encoding="utf-8")
    with pytest.raises(ValueError) as refusal:
        cli.refuse_uncommitted(source, "python")
    assert "reference-model/python/src/a.py" in str(refusal.value)
    cli.git(source, "checkout", "--", "reference-model/python/src/a.py")
    (source / "reference-model/cases/demo.json").write_text("{ }", encoding="utf-8")
    with pytest.raises(ValueError) as refusal:
        cli.refuse_uncommitted(source, "python")
    assert "cases/demo.json" in str(refusal.value)
    folder = _run_repo(tmp_path, "python")
    for action in ("run", "test", "build"):
        with pytest.raises(ValueError) as refusal:
            cli.run_action(_commands_for("python"), "python", action, folder=folder, source=source, log=io.StringIO(),
                           stream=io.BytesIO())
        assert "cases/demo.json" in str(refusal.value)


def _commands_for(language):
    return {language: {"run": [_script("pass")], "test": [_script("pass")]}}


def test_update_refreshes_an_old_layout_graph(tmp_path):
    source = _source(tmp_path)
    revision = cli.cairn_revision(source, "python", full=True)
    folder = tmp_path / "runs"
    folder.mkdir()
    project = _repo(folder / "python", {"src/a.py": "one\n", "AGENTS.md": "marker\n", "dev/tools/test_graph.py": "graph one\n",
                                         "dev/tools/test_graph_run.py": "old layout\n", "dev/tools/_test_graph/stale.py": "stale\n",
                                         "dev/tools/other.py": "kept\n"})
    before = _git(project, "rev-list", "--count", "HEAD").strip()
    cli.prepare(source, revision, "python", folder)
    assert (project / "dev/tools/test_graph.py").read_text(encoding="utf-8") == "graph two\n"
    assert (project / "dev/tools/_test_graph/core.py").is_file() and (project / "dev/tools/_session/kernel.py").is_file()
    assert (project / "dev/tools/_source_analysis/scan.py").is_file()
    assert not (project / "dev/tools/_test_graph/stale.py").exists() and not (project / "dev/tools/test_graph_run.py").exists()
    assert (project / "dev/tools/other.py").is_file() and (project / "AGENTS.md").read_text(encoding="utf-8") == "marker\n"
    assert _git(project, "rev-list", "--count", "HEAD").strip() == str(int(before) + 1)
    assert _git(project, "status", "--porcelain").strip() == ""


def test_outside_the_cairn_tree_a_revision_is_required(tmp_path):
    with pytest.raises(ValueError):
        cli.cairn_revision(tmp_path, "python")
    commands = _commands(benchmark=[{"argv": ["{python}", "-c", "import sys;print('REV', sys.argv[1])", "{revision}"]}])
    assert "REV r1.2" in _go(tmp_path, commands, action="benchmark", revision="r1.2")[1]
    with pytest.raises(ValueError):
        _go(tmp_path, commands, action="benchmark")
