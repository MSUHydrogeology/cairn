"""The compiled runners (C, C++, Fortran, Java) with no toolchain installed: reports, compile inputs, refusals and identity.

Guards:
- dev.tools._test_graph.languages.build.Build.check
- dev.tools._test_graph.languages.build.Build.verify
- dev.tools._test_graph.languages.build.ROWS
- dev.tools._test_graph.languages.build.check_inputs
- dev.tools._test_graph.languages.build.dependencies
- dev.tools._test_graph.languages.build.read_report
- dev.tools._test_graph.languages.build.tracked_sources
- dev.tools._test_graph.languages.launch.source_hashes
- dev.tools._test_graph.languages.launch.tool_file
- dev.tools._test_graph.core.paths.code_reader
- dev.tools._test_graph.languages.build.Build.compile_java
- dev.tools._test_graph.languages.build.identity
- dev.tools._test_graph.core.process.child_env
- dev.tools._test_graph.languages.launch.refuse_files
- dev.tools._test_graph.languages.launch.validate_report

"""
from __future__ import annotations

import importlib
import os
from pathlib import Path

import pytest

build = importlib.import_module("dev.tools._test_graph.languages.build")
shared = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")

COMMIT = "a" * 40
CHECKOUT = Path("/checkout").absolute()
OUTSIDE = Path("/elsewhere").absolute()
EXPECTED = {"path": "/opt/tool/bin/tool", "version": "tool 1.0"}
# One row per language: the test file the graph would run and the origin the report names for it.
FILES = {"c": "tests/test_a.c", "cpp": "tests/test_a.cpp", "fortran": "tests/test_a.f90", "java": "tests/ATest.java"}


def _config(language):
    return {"toolFolder": "dev/tools", "roots": [{"path": "tests", "kind": "tests"}, {"path": "src", "kind": "code"}],
            "plugins": {language: {"tests": "tests", "setup": "setup_groundwater.c", "canaries": []}}}


def _text(language, *, planned=("one", "two"), cases=(("one", "passed"), ("two", "passed")), name=None, origin=None, extra=""):
    name = name or FILES[language]
    out = [f"commit\t{COMMIT}", f"runtime\t{EXPECTED['path']}\t{EXPECTED['version']}", f"file\t{name}\t{origin or str(CHECKOUT / name)}"]
    out += [f"plan\t{name}\t{case}" for case in planned]
    out += [f"case\t{name}\t{case}\t{outcome}\t0.5" for case, outcome in cases]
    return ("\n".join(out) + "\n" + extra + "end\n").encode()


def _validate(language, raw, code=0):
    name = FILES[language]
    report = build.read_report(raw, code, name, COMMIT, EXPECTED)
    request = {"commit": COMMIT, "root": str(CHECKOUT),
               "files": [{"path": name, "absolute": str(CHECKOUT / name)}]}
    return shared.validate_report(report, request, EXPECTED, {}, {"r": 1}, backend=language)


@pytest.mark.parametrize("language", FILES)
def test_good_report_passes_and_a_crash_fails_the_rest(language):
    evidence = _validate(language, _text(language))
    assert shared.failed(evidence) == 0
    cut = _text(language, cases=(("one", "passed"),)).removesuffix(b"end\n")
    crashed = _validate(language, cut, code=139)
    assert shared.failed(crashed) == 1
    assert shared.fold(crashed)[0][FILES[language]]["outcome"] == "fail"


@pytest.mark.parametrize("language", FILES)
@pytest.mark.parametrize("defect", ["malformed", "foreign-file", "no-plan-line", "duplicate-case", "foreign-origin", "unplanned-case"])
def test_planted_reports_give_no_pass(language, defect):
    raw = _text(language)
    if defect == "malformed":
        raw = raw.replace(b"case\t", b"case\t\t", 1)
    elif defect == "foreign-file":
        raw = _text(language, name="tests/other.c")
    elif defect == "no-plan-line":
        raw = _text(language, planned=("one",))
    elif defect == "duplicate-case":
        raw = _text(language, cases=(("one", "passed"), ("one", "passed")))
    elif defect == "foreign-origin":
        raw = _text(language, origin=str(OUTSIDE / FILES[language]))
    elif defect == "unplanned-case":
        raw = _text(language, cases=(("one", "passed"), ("ghost", "passed")))
    with pytest.raises(ValueError):
        _validate(language, raw)


@pytest.mark.parametrize("language", FILES)
def test_a_planned_case_with_no_row_is_failed(language):
    evidence = _validate(language, _text(language, cases=(("one", "passed"),)))
    assert shared.failed(evidence) == 1


def test_dependency_lists_record_outside_inputs_and_strict_mode_refuses_them(tmp_path):
    inside, outside = tmp_path / "checkout", tmp_path / "elsewhere"
    inside.mkdir()
    outside.mkdir()
    (inside / "a.h").write_text("")
    (outside / "b.h").write_text("")
    text = f"x.o: {inside}/a.c \\\n {inside}/a.h {outside}/b.h\n"
    assert build.dependencies(text)[1:] == [f"{inside}/a.h", f"{outside}/b.h"]
    assert build.dependencies(f"a.mod x.o: {inside}/a.h\n") == [f"{inside}/a.h"]
    allowed = {(inside / "a.h").resolve()}
    folders = [(tmp_path / "build").resolve()]
    assert build.check_inputs([str(inside / "a.h"), str(outside / "b.h")], allowed, folders) == (
        [(inside / "a.h").resolve()], [(outside / "b.h").resolve()])
    with pytest.raises(ValueError):  # an absolute include outside the checkout
        build.check_inputs([str(outside / "b.h")], allowed, folders, strict=True)
    with pytest.raises(ValueError):  # a ../ include that leaves the checkout
        build.check_inputs([str(inside / ".." / "elsewhere" / "b.h")], allowed, folders, strict=True)
    with pytest.raises(ValueError):  # a header that is missing
        build.check_inputs([str(inside / "gone.h")], allowed, folders)
    with pytest.raises(ValueError):
        build.dependencies("not a dependency list")


def test_tracked_prebuilt_inputs_are_allowed_and_java_module_descriptor_is_refused():
    sha = ("0" * 40, None)
    shared.refuse_files({"reference-model/fortran/src/groundwater.mod": sha}, build.ROWS["fortran"].forbidden)
    shared.refuse_files({"reference-model/c/src/a.h.gch": sha}, build.ROWS["c"].forbidden)
    with pytest.raises(ValueError):
        shared.refuse_files({"reference-model/java/src/module-info.java": sha}, build.ROWS["java"].forbidden)
    shared.refuse_files({"src/groundwater.f90": sha}, build.ROWS["fortran"].forbidden)


def test_a_source_outside_the_code_roots_is_not_compiled():
    tracked = {name: ("0" * 40, None) for name in ("src/b.c", "src/a.c", "tests/test_a.c", "tools/x.c", "src/a.h", "src/notes.txt")}
    assert build.tracked_sources(tracked, _config("c"), build.ROWS["c"]) == ["src/a.c", "src/b.c"]
    assert build.tracked_sources(tracked, _config("fortran"), build.ROWS["fortran"]) == ["src/a.c", "src/b.c"]


def test_a_compiler_override_variable_does_not_reach_a_child(monkeypatch):
    monkeypatch.setenv("CCC_OVERRIDE_OPTIONS", "x-O0 +-Wl,-rpath,/tmp")
    monkeypatch.setenv("CPATH", "/tmp")
    monkeypatch.setenv("DYLD_INSERT_LIBRARIES", "/tmp/x.dylib")
    env = process.child_env({"TMPDIR": "/tmp/scratch"})
    assert not {"CCC_OVERRIDE_OPTIONS", "CPATH", "DYLD_INSERT_LIBRARIES"} & set(env)
    assert env["TMPDIR"] == "/tmp/scratch"


def test_a_native_child_gets_declared_settings_as_prefixed_names_only(tmp_path, monkeypatch):
    kernel = process.paths.session_kernel()
    original_reader = kernel.project_setting_variables
    monkeypatch.setattr(kernel, "project_setting_variables", lambda root, **kwargs: {
        "CAIRN_SETTING_NODE_OPTIONS": "--require=/tmp/planted.js", "CAIRN_SETTING_DATA": "recorded",
        "CAIRN_SETTING_UNSET": None})
    env = process.child_env({"TMPDIR": "/tmp/scratch"}, root=tmp_path)
    assert env["CAIRN_SETTING_NODE_OPTIONS"] == "--require=/tmp/planted.js" and env["CAIRN_SETTING_DATA"] == "recorded"
    assert "NODE_OPTIONS" not in env and "CAIRN_SETTING_UNSET" not in env and env["TMPDIR"] == "/tmp/scratch"
    assert not any(key.startswith("CAIRN_SETTING_") for key in process.child_env())
    monkeypatch.setenv("CAIRN_SETTING_UNSET", "caller-unset")
    monkeypatch.setenv("CAIRN_SETTING_DATA", "caller")
    monkeypatch.setenv("CAIRN_SETTING_UNDECLARED", "caller")
    env = process.child_env(root=tmp_path, drop=["cairn_setting_node_options"])
    assert env["CAIRN_SETTING_DATA"] == "caller" and "CAIRN_SETTING_NODE_OPTIONS" not in env
    assert env["CAIRN_SETTING_UNSET"] == "caller-unset"
    assert "CAIRN_SETTING_UNDECLARED" not in env
    from tests.test_session_interpreter import _plain_repo, _write_binding
    root = _plain_repo(tmp_path, "malformed")
    _write_binding(root, '{"interpreter": "/existing/python", "declarations": []}')
    monkeypatch.setattr(kernel, "project_setting_variables", original_reader)
    with pytest.raises(kernel.LifecycleError) as source:
        kernel.project_setting_variables(root)
    with pytest.raises(ValueError) as refusal:
        process.child_env(root=root)
    assert str(refusal.value) == str(source.value)


def test_java_class_path_holds_only_the_two_jars_and_the_build_folder(tmp_path):
    state = object.__new__(build.Build)
    state.runtime = {"junit": {"path": "/host/junit.jar"}, "gson": {"path": "/host/gson.jar"}, "javac_path": "/host/javac"}
    seen = []
    state.child = lambda argv, cwd, kind="compile", env=None: (seen.append([str(part) for part in argv]) or (0, ""))
    (tmp_path / "META-INF").mkdir()
    (tmp_path / "junit-platform.properties").write_text("junit.jupiter.extensions.autodetection.enabled=true\n")
    state.compile_java(tmp_path, ["/checkout/src/A.java"])
    argv = seen[0]
    assert argv[argv.index("-cp") + 1] == f"/host/junit.jar{os.pathsep}/host/gson.jar"
    assert "-proc:none" in argv and argv[argv.index("--release") + 1] == "11"
    assert str(tmp_path) not in argv[argv.index("-cp") + 1]
    del state.runtime["gson"]
    state.compile_java(tmp_path, ["/checkout/src/A.java"])
    assert seen[1][seen[1].index("-cp") + 1] == "/host/junit.jar"


def test_an_edit_to_the_build_file_a_harness_file_or_the_layer_changes_every_identity(tmp_path):
    config = {"toolFolder": "dev/tools"}
    names = {"launch": shared.LAUNCH_PATH, "process": shared.PROCESS_PATH, "build": build.BUILD_PATH, "driver": build.HARNESS + "/cairn_test.c",
             "header": build.HARNESS + "/cairn_test.h", "fortran": build.HARNESS + "/cairn_test.f90", "bridge": "_test_graph/languages/c/runner.py"}
    for name in names.values():
        path = tmp_path / "dev/tools" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("one\n")
    files = {key: name for key, name in names.items() if key not in ("launch", "process")}
    base = shared.source_hashes(tmp_path, config, **files)
    for key, name in names.items():
        path = tmp_path / "dev/tools" / name
        path.write_text("two\n")
        changed = shared.source_hashes(tmp_path, config, **files)
        assert changed[f"{key}_sha256"] != base[f"{key}_sha256"]
        path.write_text("one\n")
    assert shared.source_hashes(tmp_path, config, **files) == base


def test_a_header_is_a_plain_file_guarded_by_its_blob_id():
    from dev.tools._test_graph.core import paths
    config = {"rootFiles": (), "kinds": {"src/": "code", "tests/": "tests"}, "plugins": {"c": {"tests": "tests"}}}
    assert paths.kind("src/groundwater.h", config) == "code"
    assert paths.code_reader("src/groundwater.h", config) is None  # no reader: compared by blob id
    assert paths.code_reader("src/groundwater.c", config) is not None


def _state(tmp_path, tracked):
    root = (tmp_path / "checkout").resolve()
    (root / "src").mkdir(parents=True, exist_ok=True)
    config = _config("c")
    config["plugins"]["c"]["strict_inputs"] = True
    state = build.Build("c", root, config, {}, tracked, set(), tmp_path)
    state.verify = lambda name: state.verified.add(name)
    return state, root, state.build


def test_the_build_environment_carries_the_declared_settings(tmp_path, monkeypatch):
    kernel = process.paths.session_kernel()
    monkeypatch.setattr(kernel, "project_setting_variables", lambda root, **kwargs: {"CAIRN_SETTING_X": "recorded"})
    assert _state(tmp_path, {})[0].env["CAIRN_SETTING_X"] == "recorded"


def test_a_module_the_compiler_lists_by_a_relative_name_is_read_in_the_build_folder(tmp_path):
    state, root, folder = _state(tmp_path, {})
    (folder / "case_json.mod").write_text("")
    (tmp_path / "other.mod").write_text("")
    state.check(["case_json.mod"], [])
    with pytest.raises(ValueError):
        state.check(["../other.mod"], [])
    with pytest.raises(ValueError):
        state.check(["gone.mod"], [])


def test_strict_mode_refuses_a_tracked_link_to_a_header_outside_the_checkout(tmp_path):
    state, root, folder = _state(tmp_path, {"src/good.h": ("0" * 40, None), "src/evil.h": ("0" * 40, "120000")})
    outside = tmp_path / "outside.h"
    outside.write_text("")
    (root / "src/good.h").write_text("")
    (root / "src/evil.h").symlink_to(outside)
    state.check([str(root / "src/good.h")], [])
    with pytest.raises(ValueError):
        state.check([str(root / "src/evil.h")], [])


def test_a_build_input_is_used_only_while_its_bytes_match_the_commit(tmp_path):
    from dev.tools._test_graph.core import trees

    def blob(data):
        digest = trees.blob_digest(len(data))
        digest.update(data)
        return digest.hexdigest()

    root = (tmp_path / "checkout").resolve()
    (root / "src").mkdir(parents=True)
    files = {"src/a.h": b"int a;\n", "src/a.pch": b"\0precompiled\0"}
    for name, data in files.items():
        (root / name).write_bytes(data)
    tracked = {name: (blob(data), None) for name, data in files.items()}
    state = build.Build("c", root, _config("c"), {}, tracked, set(), tmp_path)
    assert state.verify("src/a.h") == root / "src/a.h" and "src/a.h" in state.verified
    assert state.verify("src/a.pch") == root / "src/a.pch" and "src/a.pch" in state.verified_prebuilt
    # Use a readable untracked file to distinguish list membership from absence.
    untracked = root / "src/untracked.h"
    untracked.write_bytes(files["src/a.h"])
    with pytest.raises(ValueError):
        state.verify("src/untracked.h")
    for name, data in files.items():
        (root / name).write_bytes(b"changed after the commit\n")
        with pytest.raises(ValueError):
            state.verify(name)
        (root / name).write_bytes(data)
        assert state.verify(name) == root / name
