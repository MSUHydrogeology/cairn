"""The shared launch layer: reports, programs, folders, pins and the bounded child, with no toolchain installed.

Guards:
- dev.tools._test_graph.languages.launch.check_origins
- dev.tools._test_graph.languages.launch.check_pins
- dev.tools._test_graph.core.process.file_sha256
- dev.tools._test_graph.languages.launch.host_folder
- dev.tools._test_graph.languages.launch.join
- dev.tools._test_graph.languages.launch.parse_lines
- dev.tools._test_graph.languages.launch.read_locked
- dev.tools._test_graph.languages.launch.read_places
- dev.tools._test_graph.languages.launch.refuse_files
- dev.tools._test_graph.languages.launch.request_lines
- dev.tools._test_graph.core.process.run_child
- dev.tools._test_graph.languages.launch.toolchain
- dev.tools._test_graph.languages.launch.validate_report
- dev/tools/_test_graph/languages/interpreted.py::_note
- dev.tools._test_graph.languages.interpreted.progress_check
- dev.tools._test_graph.languages.launch.skip_details
- dev.tools._test_graph.languages.launch.with_skips
- dev/tools/_test_graph/core/formats.py::progress_file_line
- dev/tools/_test_graph/core/paths.py::test_plugin
- dev/tools/_session/environment.py::folder_refusal
- dev.tools._test_graph.languages.launch.failed
- dev.tools._test_graph.languages.launch.fold
- dev.tools._test_graph.languages.launch.read
- dev.tools._test_graph.core.process.child_env
- dev.tools._test_graph.languages.matlab.runner.facts
- dev.tools._test_graph.languages.r.runner.check_loaded
- dev.tools._test_graph.languages.r.runner.library_folder
- dev.tools._test_graph.languages.r.runner.package_checksum
- dev.tools._test_graph.languages.r.runner.validate_settings
- dev.tools._test_graph.languages.launch.case_outcomes
- dev.tools._test_graph.languages.launch.plain_file
- dev.tools._test_graph.languages.launch.interface
- dev.tools._test_graph.core.paths.in_support_folder
- dev.tools._test_graph.core.paths.is_test_file
- dev/tools/_test_graph/languages/c/reader.py
- dev/tools/_test_graph/languages/cpp/reader.py
- dev/tools/_test_graph/languages/fortran/reader.py
- dev/tools/_test_graph/languages/java/reader.py
- dev/tools/_test_graph/languages/javascript/reader.py
- dev/tools/_test_graph/languages/julia/reader.py
- dev/tools/_test_graph/languages/r/reader.py
- dev/tools/_test_graph/languages/rust/reader.py
- dev/tools/_source_analysis/scan.py::table_parser
- dev/tools/_source_analysis/scan.py::section_lines
- dev/tools/_source_analysis/scan.py::sections
- dev.tools._test_graph.core.scan.Reader.file_marks
- dev.tools._test_graph.core.scan.Reader.declared_skip
- dev.tools._source_analysis.scan.Language
- dev.tools._source_analysis.scan.Reader.summarize_parsed
- dev.tools._test_graph.core.scan.case_pattern
- dev.tools._test_graph.languages.matlab.reader._CASES
- dev.tools._test_graph.languages.registry.test_files
- dev.tools._test_graph.core.status.classify_file
- dev.tools._test_graph.languages.julia.runner._REFUSED_NAMES
- dev.tools._test_graph.languages.julia.runner.check_manifest
- dev.tools._test_graph.languages.python.runner.identity
- dev.tools._test_graph.languages.r.runner._child
- dev.tools._test_graph.languages.r.runner._facts
- dev.tools._test_graph.languages.r.runner.check_places
- dev.tools._test_graph.languages.r.runner.split_report
- dev.tools._test_graph.languages.rust.runner._FORBIDDEN
- dev.tools._test_graph.languages.rust.runner._cargo_home
- dev.tools._test_graph.languages.rust.runner.check_manifest
- dev.tools._test_graph.languages.rust.runner.check_metadata
- dev.tools._test_graph.languages.rust.runner.check_sources
- dev.tools._test_graph.languages.rust.runner.dependency_sources
- dev.tools._test_graph.languages.rust.runner.parse_list
- dev.tools._test_graph.languages.rust.runner.parse_run
- dev.tools._test_graph.languages.rust.runner.refuse_cargo_config
- dev/tools/_test_graph/languages/javascript/test_graph_javascript_runner.js

Whole-file guard reasons:
dev/tools/_test_graph/languages/c/reader.py — computed-load
dev/tools/_test_graph/languages/cpp/reader.py — computed-load
dev/tools/_test_graph/languages/fortran/reader.py — computed-load
dev/tools/_test_graph/languages/java/reader.py — computed-load
dev/tools/_test_graph/languages/javascript/reader.py — computed-load
dev/tools/_test_graph/languages/julia/reader.py — computed-load
dev/tools/_test_graph/languages/r/reader.py — computed-load
dev/tools/_test_graph/languages/rust/reader.py — computed-load
dev/tools/_test_graph/languages/javascript/test_graph_javascript_runner.js — document
"""
from __future__ import annotations

import importlib
import io
import os
import shutil
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink, place_program

layer = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")

COMMIT = "a" * 40
RUNTIME = {"path": "/opt/tool/bin/tool", "version": "tool 1.0"}


def _request(root: Path, names=("tests/a.test",)):
    return {"commit": COMMIT, "root": str(root),
            "files": [{"path": name, "absolute": str(root / name)} for name in names]}


def _lines(root: Path, *, name="tests/a.test", planned=("one", "two"), cases=(("one", "passed"), ("two", "passed")),
           origin=None, runtime=RUNTIME, commit=COMMIT, extra=""):
    out = [f"commit\t{commit}", f"runtime\t{runtime['path']}\t{runtime['version']}",
           f"file\t{name}\t{origin or root / name}"]
    out += [f"plan\t{name}\t{case}" for case in planned]
    out += [f"case\t{name}\t{case}\t{outcome}\t0.5" for case, outcome in cases]
    return "\n".join(out) + "\n" + extra + "end\n"


def _validate(root, text, request=None):
    report = layer.parse_lines(text)
    return layer.validate_report(report, request or _request(root), RUNTIME, {}, {"r": 1}, backend="x")


def _outcomes(evidence, name="tests/a.test"):
    return {case: ("passed" if value["passed"] else "failed" if value["failed"] else "incomplete")
            for case, value in evidence["files"][name]["outcomes"].items()}


def test_valid_report_passes(tmp_path):
    evidence = _validate(tmp_path, _lines(tmp_path))
    assert _outcomes(evidence) == {"one": "passed", "two": "passed"}
    assert layer.failed(evidence) == 0
    rows, reason = layer.fold(evidence)
    assert not reason and rows["tests/a.test"]["outcome"] == "pass"


@pytest.mark.parametrize("defect", ["foreign-file", "foreign-runtime", "foreign-commit", "foreign-origin",
                                    "duplicate-case", "foreign-case", "malformed", "cut-short", "bad-outcome",
                                    "refused", "skip-of-a-pass", "skip-of-a-foreign-case", "skip-kind",
                                    "repeated-skip"])
def test_bad_report_is_refused(tmp_path, defect):
    text = _lines(tmp_path)
    if defect == "foreign-file":
        text = _lines(tmp_path, name="tests/other.test")
    elif defect == "foreign-runtime":
        text = _lines(tmp_path, runtime={"path": "/elsewhere/tool", "version": "tool 1.0"})
    elif defect == "foreign-commit":
        text = _lines(tmp_path, commit="b" * 40)
    elif defect == "foreign-origin":
        text = _lines(tmp_path, origin="/elsewhere/a.test")
    elif defect == "duplicate-case":
        text = _lines(tmp_path, cases=(("one", "passed"), ("one", "passed")))
    elif defect == "foreign-case":
        text = _lines(tmp_path, cases=(("one", "passed"), ("ghost", "passed")))
    elif defect == "malformed":
        text = text.replace("case\t", "case\t\t", 1)
    elif defect == "cut-short":
        text = text.removesuffix("end\n")
    elif defect == "bad-outcome":
        text = _lines(tmp_path, cases=(("one", "skipped"), ("two", "passed")))
    elif defect == "refused":
        text = f"refuse\tcode\nend\n"
    elif "skip" in defect:
        skip = {"skip-of-a-pass": "two\tskipped\twhy\t3", "skip-of-a-foreign-case": "ghost\tskipped\twhy\t3",
                "skip-kind": "one\tbroken\twhy\t3", "repeated-skip": "one\tskipped\twhy\t3"}[defect]
        lines = f"skip\ttests/a.test\t{skip}\n" * (2 if defect == "repeated-skip" else 1)
        text = _lines(tmp_path, cases=(("one", "incomplete"), ("two", "passed")), extra=lines)
    with pytest.raises(ValueError):
        _validate(tmp_path, text)


def test_missing_results_never_pass(tmp_path):
    unreported = _validate(tmp_path, _lines(tmp_path, cases=(("one", "passed"),)))
    assert _outcomes(unreported) == {"one": "passed", "two": "failed"}
    assert layer.failed(unreported) == 1
    assert layer.fold(unreported)[0]["tests/a.test"]["outcome"] == "fail"
    absent = _validate(tmp_path, f"commit\t{COMMIT}\nruntime\t{RUNTIME['path']}\t{RUNTIME['version']}\nend\n")
    assert layer.failed(absent) == 1
    assert layer.fold(absent)[0]["tests/a.test"]["outcome"] == "fail"
    empty = _validate(tmp_path, _lines(tmp_path, planned=(), cases=()))
    assert layer.failed(empty) == 1
    assert layer.fold(empty)[0]["tests/a.test"]["outcome"] == "fail"


@pytest.mark.parametrize("first, second, outcome, status", [
    ("incomplete", "passed", "pass", 0),
    ("incomplete", "incomplete", "skip", 0),
    ("incomplete", "failed", "fail", 1),
])
def test_native_file_outcomes_with_skips(tmp_path, first, second, outcome, status):
    path = "tests/a.test"
    named = f"skip\t{path}\tone\tskipped\twhy\t7\n"  # the first case says why it skipped; a second says nothing
    evidence = _validate(tmp_path, _lines(tmp_path, cases=(("one", first), ("two", second)), extra=named))
    assert layer.failed(evidence) == status
    row = layer.fold(evidence)[0][path]
    assert row["outcome"] == outcome
    expected = {f"{path}::one": {"outcome": "skipped", "phase": "call", "reason": "why",
                                 "source": {"kind": "call", "path": path, "line": 7}}}
    if second == "incomplete":
        expected[f"{path}::two"] = {"outcome": "skipped", "phase": None, "reason": None, "source": None}
    assert row.get("skips") == expected
    if outcome == "pass":
        from dev.tools._test_graph.languages import interpreted

        interpreted._note(tmp_path, evidence)
        formats = importlib.import_module("dev.tools._test_graph.core.formats")
        graph_status = importlib.import_module("dev.tools._test_graph.core.status")
        raw = (tmp_path / formats.PROGRESS_NAME).read_bytes()
        line = formats.load_json(raw, formats.PROGRESS_LIMIT)
        saved_path, collected, outcomes, _seconds = formats.progress_file_line(line, {path})
        result = graph_status.classify_file(collected, outcomes)
        assert saved_path == path and result["outcome"] == "pass" and result["skipped"] == 1
        assert interpreted.progress_check(line, result, None, None)["skips"] == expected


def test_parse_lines_refuses_unknown_and_repeated_lines():
    base = f"commit\t{COMMIT}\nend\n"
    for text in (base.replace("commit", "mystery"), base + "end\n", "commit\tx\ncommit\ty\nend\n", "end"):
        with pytest.raises(ValueError):
            layer.parse_lines(text)


def test_check_pins():
    assert layer.check_pins([("b", "1", "x"), ("a", "2", "y")]) == [("a", "2", "y"), ("b", "1", "x")]
    with pytest.raises(ValueError):
        layer.check_pins([("a", "1", "")])
    with pytest.raises(ValueError):
        layer.check_pins([("a", "1", None)])
    with pytest.raises(ValueError):
        layer.check_pins([("a", "1", "x"), ("evil", "1", "y")], allowed={"a"})
    assert layer.check_pins([("a", "1", "x")], allowed={"a"})


def test_refuse_files():
    tracked = {"reference-model/julia/Project.toml": ("0" * 40, None),
               "reference-model/julia/Manifest-v1.13.toml": ("0" * 40, None)}
    with pytest.raises(ValueError):
        layer.refuse_files(tracked, ["*/Manifest-v*.toml"])
    with pytest.raises(ValueError):
        layer.refuse_files({"x/.CARGO/Config.toml": ("0" * 40, None)}, ["*/.cargo/config.toml"])
    layer.refuse_files({"reference-model/julia/Project.toml": ("0" * 40, None)}, ["*/Manifest-v*.toml"])


def test_a_linked_input_is_read_a_linked_report_is_refused_and_a_linked_program_is_not_hashed(tmp_path):
    real = tmp_path / "real.txt"
    real.write_bytes(b"data")
    linked = tmp_path / "linked.txt"
    try:
        linked.symlink_to(real)
    except OSError:
        pytest.skip("links are not available here")
    assert layer.read(linked, 100, follow_links=True) == b"data"      # an input the project owns
    with pytest.raises(ValueError):
        layer.read(linked, 100)                                        # a report Cairn reads back
    assert layer.read(real, 100) == b"data"
    assert process.file_sha256(real) == __import__("hashlib").sha256(b"data").hexdigest()
    with pytest.raises((OSError, RuntimeError)):
        process.file_sha256(linked)


def test_the_matlab_install_facts_follow_a_linked_version_file(tmp_path):
    from dev.tools._test_graph.languages.matlab import runner as matlab

    install = tmp_path / "matlab"
    (install / "bin").mkdir(parents=True)
    real = tmp_path / "VersionInfo.real.xml"
    real.write_bytes(b"<MathWorks_version_info><version>26.1.0</version><release>R2026a</release></MathWorks_version_info>")
    try:
        (install / "VersionInfo.xml").symlink_to(real)
    except OSError:
        pytest.skip("links are not available here")
    program = {"path": str(install / "bin" / "matlab")}
    try:
        facts = matlab.facts(tmp_path, {}, program)
    except (ValueError, KeyError) as error:   # the fixture XML is minimal: the read itself must not be what refuses
        assert "linked" not in str(error) and "missing" not in str(error), error
    else:
        assert facts


def test_host_folder(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    root.mkdir()
    depot = tmp_path / "depot"
    depot.mkdir()
    monkeypatch.delenv("CAIRN_TEST_FOLDER", raising=False)
    with pytest.raises(ValueError):
        layer.host_folder("CAIRN_TEST_FOLDER", root)
    monkeypatch.setenv("CAIRN_TEST_FOLDER", str(depot))
    assert layer.host_folder("CAIRN_TEST_FOLDER", root) == depot.resolve()
    inside = root / "depot"
    inside.mkdir()
    for bad in (str(inside), "relative/depot", str(tmp_path / "missing"), f"{depot}{os.pathsep}{depot}"):
        monkeypatch.setenv("CAIRN_TEST_FOLDER", bad)
        with pytest.raises(ValueError):
            layer.host_folder("CAIRN_TEST_FOLDER", root)
    monkeypatch.setenv("CAIRN_TEST_FOLDER", str(depot))
    with pytest.raises(ValueError):
        layer.host_folder("CAIRN_TEST_FOLDER", tmp_path / f"check{os.pathsep}out")


def test_host_folder_refuses_network_path_before_file_access(tmp_path, monkeypatch):
    importlib.import_module("dev.tools._test_graph.core.paths").session_kernel()  # Load the installed validator before blocking file access.
    monkeypatch.setenv("CAIRN_TEST_FOLDER", "//example.invalid/share/x")

    def unexpected(*args, **kwargs):
        pytest.fail("folder spelling reached the filesystem")

    with monkeypatch.context() as guarded:
        guarded.setattr(os, "stat", unexpected)
        guarded.setattr(Path, "resolve", unexpected)
        with pytest.raises(ValueError):
            layer.host_folder("CAIRN_TEST_FOLDER", tmp_path)


def test_toolchain(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    root.mkdir()
    program = Path(sys.executable).resolve()
    monkeypatch.setenv("CAIRN_TEST_TOOL", str(program))
    found = layer.toolchain("CAIRN_TEST_TOOL", None, ["-c", "print('tool 1.0')"], root=root)
    assert found["version"] == "tool 1.0" and found["path"] == str(program)
    changed = Path(shutil.which("git")).resolve()
    monkeypatch.setenv("CAIRN_TEST_TOOL", str(changed))
    assert layer.toolchain("CAIRN_TEST_TOOL", None, ["--version"], root=root)["sha256"] != found["sha256"]
    inside = root / "tool"
    inside.write_text("#!/bin/sh\necho x\n")
    inside.chmod(0o755)
    link = tmp_path / "link"
    make_symlink(link, inside)
    for bad in (str(inside), str(link), "tool", str(tmp_path / "missing")):
        monkeypatch.setenv("CAIRN_TEST_TOOL", bad)
        with pytest.raises(ValueError):
            layer.toolchain("CAIRN_TEST_TOOL", None, ["--version"], root=root)
    monkeypatch.delenv("CAIRN_TEST_TOOL")
    with pytest.raises(ValueError):
        layer.toolchain("CAIRN_TEST_TOOL", None, None, root=root)


@pytest.mark.parametrize("host, inherited, expected", [
    ("nt", {"SYSTEMROOT": "system", "FIXTURE_ONLY": "allowed"}, {"SYSTEMROOT": "system", "FIXTURE_ONLY": "allowed"}),
    ("posix", {"HOME": "profile", "home": "lowercase", "FIXTURE_ONLY": "allowed"}, {"HOME": "profile"}),
])
def test_child_environment_matches_host_name_rules(monkeypatch, host, inherited, expected):
    monkeypatch.setattr(process, "HOST_ENV", process.HOST_ENV | {"Fixture_Only"})
    monkeypatch.setattr(process, "os", SimpleNamespace(
        name=host, environ={**inherited, "PATH": "inherited", "CAIRN_UNLISTED": "dropped"}, defpath="default"))
    assert process.child_env() == {**expected, "PATH": "default"}


def test_child_is_bounded_and_scrubbed(tmp_path, monkeypatch):
    monkeypatch.setenv("CAIRN_SECRET_SETTING", "leak")
    with_report = sys.platform != "win32"
    code, output, report = process.run_child(
        [sys.executable, "-c", "import os,sys\nprint(sorted(k for k in os.environ if k.startswith('CAIRN')))\n"
         "if 'CAIRN_REPORT_FD' in os.environ: os.write(int(os.environ['CAIRN_REPORT_FD']), b'hello')\n"
         "print(sys.stdin.read())"],
        process.child_env({"CAIRN_X": "1"}), tmp_path, {"seconds": 30, "output": 4096}, stdin=b"request", report=with_report)
    assert code == 0 and report == (b"hello" if with_report else b"")
    assert b"CAIRN_SECRET_SETTING" not in output and b"CAIRN_X" in output and b"request" in output
    with pytest.raises(ValueError):
        process.run_child([sys.executable, "-c", "import time; time.sleep(30)"], process.child_env(), tmp_path,
                         {"seconds": 0.3, "output": 4096})
    with pytest.raises(ValueError):
        process.run_child([sys.executable, "-c", "print('x' * 100000)"], process.child_env(), tmp_path,
                         {"seconds": 30, "output": 1000})
    with pytest.raises(ValueError):
        process.run_child([str(tmp_path / "missing")], process.child_env(), tmp_path, {"seconds": 5, "output": 100})


def test_origins(tmp_path):
    layer.check_origins(tmp_path, [(str(tmp_path / "a"), str(tmp_path / "a"))])
    for requested, found in ((str(tmp_path / "a"), str(tmp_path / "b")), ("/elsewhere/a", "/elsewhere/a"),
                             (str(tmp_path / "a"), None)):
        with pytest.raises(ValueError):
            layer.check_origins(tmp_path, [(requested, found)])


def test_request_lines_refuse_odd_text(tmp_path):
    assert b"file\ta\t/abs/a\n" in layer.request_lines(COMMIT, tmp_path, "d", "s", [("a", "/abs/a")])
    with pytest.raises(ValueError):
        layer.request_lines(COMMIT, tmp_path, "d", "s", [("a\tb", "/abs/a")])


# ---------------------------------------------------------------------------
# The registry and the readers
# ---------------------------------------------------------------------------

READERS = {
    "javascript": {
        "module": "dev.tools._test_graph.languages.javascript.reader", "suffix": ".js",
        "test": "tests/a.test.js", "plain": "tests/helper.js", "setup": "setup_groundwater.js",
        "source": """\
            // Promises:
            // - Solves the thing.
            // Guards:
            // - src/groundwater.js
            import { solve } from './groundwater.js';
            const pattern = /a\\/[/]b/g; // a pattern with a slash in a class
            const text = `two
            lines with { a brace`;
            export function first(x) {
              return x / 2; /* half */
            }
            export class Second { method() { return "}"; } }
            const third = {
              value: 1,
            };
            """,
        "names": {"pattern", "first", "Second", "third"}, "comment": "// a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "first", "broken": "function f() {\n",
        "block": {"members": ("Model.solve", "Model.#execute"), "public": {"Model.solve": True, "Model.#execute": False},
                  "source": """\
            export class Model {
              // Promises:
              // - Halves the value.
              solve(x) {
                return x / 2;
              }
              #execute(x) { return this.solve(x); }
            }
            """},
    },
    "julia": {
        "module": "dev.tools._test_graph.languages.julia.reader", "suffix": ".jl",
        "test": "test/test_a.jl", "plain": "test/helper.jl", "setup": "setup_groundwater.jl",
        "source": """\
            # Promises:
            # - Solves the thing.
            # Guards:
            # - src/Groundwater.jl
            using Test
            #= a block
            #= nested =# comment =#
            function first(x::Int)
                y = x'
                s = "a \\" quote" * \"\"\"tri
            ple\"\"\"
                if x > 1 && [1, 2][end] == 2
                    return 1
                end
                return [i for i in 1:3 if i > 1]
            end
            second(x) = x + 1
            module Inner
              third() = 2
            end
            struct Fourth
              a::Int
            end
            @testset "a" begin
              @test first(1) == 1
            end
            """,
        "names": {"first", "second", "Inner", "Fourth"}, "qualified": {"Inner.third"},
        "comment": "# a new comment line\n",
        "edit": ("x + 1", "x + 2"), "owner": "second", "broken": "function f()\n  x = 1\n",
        "block": {"members": ("Gw.solve", "Gw.execute"), "public": {"Gw.solve": True, "Gw.execute": False},
                  "docstring": True, "source": """\
            module Gw
            export solve
            \"\"\"
            Promises:
            - Halves the value.
            \"\"\"
            function solve(x)
                return x / 2
            end
            execute(x) = solve(x)
            end
            """},
    },
    "rust": {
        "module": "dev.tools._test_graph.languages.rust.reader", "suffix": ".rs",
        "test": "tests/test_a.rs", "plain": "tests/helper.rs", "setup": "setup_groundwater.rs",
        "source": """\
            #![allow(dead_code)]
            // Promises:
            // - Solves the thing.
            // Guards:
            // - src/lib.rs
            use std::fmt;
            /* a block /* nested */ comment with { a brace */
            #[derive(Debug)]
            pub struct Second<'a> { name: &'a str }
            impl<'a, T: Into<String>> fmt::Display for Second<'a> {
                fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { write!(f, "}") }
            }
            impl Second<'static> { fn named() -> char { '{' } }
            pub const WIDTH: f64 = 2.0;
            pub fn first<'b>(x: &'b str, y: char) -> &'b str {
                let raw = r#"a " quote and a { brace"#;
                let escaped = '\\'';
                let bytes = br"}";
                if y == 'a' { x } else { &raw[1..] }
            }
            macro_rules! third { () => { 1 }; }
            mod fourth { pub fn inner() {} }
            """,
        "names": {"first", "Second", "WIDTH", "third", "fourth"}, "qualified": {"Second.fmt"},
        "comment": "// a new comment line\n",
        "edit": ("&raw[1..]", "&raw[2..]"), "owner": "first", "broken": "fn f() {\n",
        "block": {"members": ("Model.solve", "Model.execute"), "public": {"Model.solve": True, "Model.execute": False},
                  "source": """\
            pub struct Model;
            impl Model {
                /// Promises:
                /// - Halves the value.
                pub fn solve(&self, x: f64) -> f64 {
                    x / 2.0
                }
                fn execute(&self, x: f64) -> f64 { self.solve(x) }
            }
            """},
    },
    "r": {
        "module": "dev.tools._test_graph.languages.r.reader", "suffix": ".R",
        "test": "tests/test-a.R", "plain": "tests/helper.R", "setup": "setup_groundwater.R",
        "source": """\
            #!/usr/bin/env Rscript
            # Promises:
            # - Solves the thing.
            # Guards:
            # - R/groundwater_solve.R
            library(testthat)
            first <- function(x) {
              text <- r"-(a ) quote and a { brace)-"
              names <- c("a # not a comment", 'it\\'s', `odd { name`)
              x / 2 # half
            }
            second = function(x) x + 1
            `third` <- \\(x) {
              paste0("two
            lines with { a brace")
            }
            test_that("a", { expect_equal(first(2), 1) })
            """,
        "names": {"first", "second", "`third`"}, "comment": "# a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "first", "broken": "f <- function() {\n",
        "block": {"members": ("solve", ".execute"), "public": {"solve": True, ".execute": False},
                  "source": """\
            #' Promises:
            #' - Halves the value.
            solve <- function(x) {
              x / 2
            }
            .execute <- function(x) solve(x)
            """},
    },
    "c": {
        "module": "dev.tools._test_graph.languages.c.reader", "suffix": ".c",
        "test": "tests/test_a.c", "plain": "src/helper.c", "setup": "setup_groundwater.c",
        "source": """\
            // Promises:
            // - Solves the thing.
            // Guards:
            // - src/groundwater.c
            #include "support.h"
            #define TWICE(x) \\
                ((x) * 2)
            static double first(double x) {
              return x / 2; /* half */
            }
            struct second { const char *s; };
            const char *third(void) { return "}"; }
            """,
        "names": {"first", "second", "third"}, "comment": "// a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "first", "broken": "int f(void) {\n",
        "block": {"members": ("solve", "execute"), "public": {"solve": True, "execute": False},
                  "source": """\
            // Promises:
            // - Halves the value.
            double solve(double x) {
              return x / 2;
            }
            static double execute(double x) { return solve(x); }
            """},
    },
    "cpp": {
        "module": "dev.tools._test_graph.languages.cpp.reader", "suffix": ".cpp",
        "test": "tests/test_a.cpp", "plain": "src/helper.cpp", "setup": "setup_groundwater.cpp",
        "source": """\
            // Promises:
            // - Solves the thing.
            // Guards:
            // - src/groundwater.cpp
            #include "support.h"
            static double first(double x) {
              return x / 2; /* half */
            }
            class Second { public: int method() { return 1; } };
            const char *third() { return "}"; }
            """,
        "names": {"first", "Second", "third"}, "comment": "// a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "first", "broken": "int f() {\n",
        "block": {"members": ("gw.solve", "gw.execute"), "public": {"gw.solve": True, "gw.execute": False},
                  "source": """\
            #include "support.h"
            namespace gw {
            /// Promises:
            /// - Halves the value.
            double solve(double x) {
              return x / 2;
            }
            static double execute(double x) { return solve(x); }
            }
            """},
    },
    "fortran": {
        "module": "dev.tools._test_graph.languages.fortran.reader", "suffix": ".f90",
        "test": "tests/test_a.f90", "plain": "src/helper.f90", "setup": "setup_groundwater.f90",
        "source": """\
            ! Promises:
            ! - Solves the thing.
            ! Guards:
            ! - src/groundwater.f90
            module first
              implicit none
            contains
              real function half(x)
                real, intent(in) :: x
                half = x / 2   ! half
              end function
            end module first
            program Second
              use first
              print *, 'end module'
            end program Second
            """,
        "names": {"first", "second"}, "comment": "! a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "half", "broken": "module broken\n  implicit none\n",
        "block": {"members": ("solve", "execute"), "public": {"solve": True, "execute": False},
                  "source": """\
            module gw
              implicit none
              private
              public :: solve
            contains
              !> Promises:
              !> - Halves the value.
              real function solve(x)
                real, intent(in) :: x
                solve = x / 2
              end function solve
              real function execute(x)
                real, intent(in) :: x
                execute = solve(x)
              end function execute
            end module gw
            """},
    },
    "java": {
        "module": "dev.tools._test_graph.languages.java.reader", "suffix": ".java",
        "test": "tests/ATest.java", "plain": "src/Helper.java", "setup": "SetupGroundwater.java",
        "source": """\
            // Promises:
            // - Solves the thing.
            // Guards:
            // - src/Groundwater.java
            import org.junit.jupiter.api.Test;
            class First {
              double half(double x) {
                return x / 2; /* half */
              }
            }
            public final class Second { String third() { return "}"; } }
            """,
        "names": {"First", "Second"}, "qualified": {"First.half"}, "comment": "// a new comment line\n",
        "edit": ("x / 2", "x / 3"), "owner": "First.half", "broken": "class Broken {\n",
        "block": {"members": ("Model.solve", "Model.execute"), "public": {"Model.solve": True, "Model.execute": False},
                  "source": """\
            public class Model {
              /**
               * Promises:
               * - Halves the value.
               */
              public double solve(double x) {
                return x / 2;
              }
              double execute(double x) { return solve(x); }
            }
            """},
    },
}


def _reader(language):
    return importlib.import_module(READERS[language]["module"])


@pytest.mark.parametrize("language", READERS)
def test_reader_finds_top_level_definitions(language):
    row = READERS[language]
    source = textwrap.dedent(row["source"]).encode()
    facts = _reader(language).summarize(row["test"], source, {}, isTest=True, declarations=True)
    assert row["names"] <= set(facts["kinds"])
    assert {name for name in facts["kinds"] if "." in name} == row.get("qualified", set())
    assert len(facts["fileGuards"]) == 1 and not facts["guardIssues"]


@pytest.mark.parametrize("language", READERS)
def test_reader_digests_follow_code_not_comments(language):
    row = READERS[language]
    reader = _reader(language)
    source = textwrap.dedent(row["source"])
    _, base = reader.definition_digests(source.encode(), promises=False)
    commented = source + row["comment"]
    assert reader.definition_digests(commented.encode(), promises=False)[1] == base
    assert reader.file_digest(row["plain"], commented.encode(), "blob") == reader.file_digest(
        row["plain"], source.encode(), "blob")
    old, new = row["edit"]
    _, edited = reader.definition_digests(source.replace(old, new).encode(), promises=False)
    changed = {key for key in set(base) | set(edited) if base.get(key) != edited.get(key)}
    assert row["owner"] in changed


@pytest.mark.parametrize("language", READERS)
def test_reader_refuses_unreadable_files(language):
    row = READERS[language]
    reader = _reader(language)
    assert reader.summarize(row["plain"], row["broken"].encode(), {}) is None
    assert reader.definition_digests(row["broken"].encode(), promises=False)[0]
    assert reader.file_digest(row["plain"], row["broken"].encode(), "blob") == "blob"
    mark = {"julia": "#", "r": "#", "fortran": "!"}.get(language, "//")
    bad_header = f"{mark} Guards:\n{mark} - not a path\n".encode()
    assert reader.summarize(row["test"], bad_header, {}, isTest=True)["guardIssues"]
    assert reader.summarize(row["plain"], bad_header, {}) is None


@pytest.mark.parametrize("language", READERS)
def test_reader_gives_a_member_its_block_its_lines_and_its_visibility(language):
    row, reader = READERS[language], _reader(language)
    block = row["block"]
    member, sibling = block["members"]
    source = textwrap.dedent(block["source"])
    facts = reader.summarize(row["plain"], source.encode(), {}, declarations=True)
    assert set(facts["declarations"]) == {member + "#promises"}
    assert {name: name in facts["public"] for name in (member, sibling)} == block["public"]
    _, base = reader.definition_digests(source.encode(), promises=True)

    def changed(old, new):
        _, edited = reader.definition_digests(source.replace(old, new).encode(), promises=True)
        return {key for key in set(base) | set(edited) if base.get(key) != edited.get(key)}

    assert changed("x / 2", "x / 3") == {member}
    docstring = {member} if block.get("docstring") else set()
    assert changed("Halves the value.", "Halves the input.") == {member + "#promises"} | docstring
    # A file block, a blank line, then the first definition's block: each keeps its own Promises.
    mark = {"julia": "#", "r": "#", "fortran": "!"}.get(language, "//")
    opened = f"{mark} Promises:\n{mark} - Opens the file.\n\n{source}"
    facts = reader.summarize(row["plain"], opened.encode(), {}, declarations=True)
    assert set(facts["declarations"]) == {member + "#promises", "@__promises__"}


# One test file per language: ``{file}`` sits in the opening comments (a blank line follows it), ``{case}`` directly
# above the case, ``{stray}`` above no case; then the case's name, its skip form's text and where the driver reports
# it (a line or the mark).
HOST_REASON = "requires native posix test host"
HOSTS = {
    "javascript": ("tests/a.test.js", """\
        // Guards:
        // - src/a.js
        {file}import test from 'node:test';

        {stray}const helper = 1;

        {case}test('first', (t) => {
          t.skip('requires native posix test host');
        });
        """, "first", "t.skip('requires native posix test host')", 8),
    "r": ("tests/test-a.R", """\
        # Guards:
        # - R/a.R
        {file}source("support.R")

        {stray}helper <- 1

        {case}test_that("first", {
          skip_if(.Platform$OS.type == "windows", "requires native posix test host")
        })
        """, "first", 'skip_if(.Platform$OS.type == "windows", "requires native posix test host")', 8),
    "julia": ("test/test_a.jl", """\
        # Guards:
        # - src/A.jl
        {file}using Test

        {stray}const helper = 1

        {case}@testset "first" begin
            @test_skip "requires native posix test host"
        end
        """, "first", '@test_skip "requires native posix test host"', None),
    "rust": ("tests/test_a.rs", """\
        // Guards:
        // - src/lib.rs
        {file}use std::fs;

        {stray}const HELPER: i32 = 1;

        {case}#[test]
        #[cfg_attr(windows, ignore = "requires native posix test host")]
        fn first() {}
        """, "first", '#[cfg_attr(windows, ignore = "requires native posix test host")]', "mark"),
    "c": ("tests/test_a.c", """\
        // Guards:
        // - src/a.c
        {file}#include "cairn_test.h"

        {stray}static int helper = 1;

        {case}CAIRN_CASE(first) {
            CAIRN_SKIP("requires native posix test host");
        }
        CAIRN_CLOSE()
        """, "first", 'CAIRN_SKIP("requires native posix test host")', 8),
    "cpp": ("tests/test_a.cpp", """\
        // Guards:
        // - src/a.cpp
        {file}#include "cairn_test.h"

        {stray}static int helper = 1;

        {case}CAIRN_CASE(first) {
            CAIRN_SKIP("requires native posix test host");
        }
        CAIRN_CLOSE()
        """, "first", 'CAIRN_SKIP("requires native posix test host")', 8),
    "fortran": ("tests/test_a.f90", """\
        ! Guards:
        ! - src/a.f90
        {file}program test_a
          use cairn_test
          implicit none
          call cairn_plan('first')
          call cairn_start(__FILE__)
          call first()
          call cairn_finish()
        contains
        {stray}  subroutine helper()
          end subroutine

        {case}  subroutine first()
            call cairn_begin('first')
            call cairn_skip('requires native posix test host')
            call cairn_end()
          end subroutine
        end program
        """, "first", "call cairn_skip('requires native posix test host')", None),
    "java": ("tests/ATest.java", """\
        // Guards:
        // - src/A.java
        {file}import org.junit.jupiter.api.Test;

        public class ATest {
        {stray}    private static final int HELPER = 1;

        {case}    @Test
            @DisabledOnOs(value = OS.WINDOWS, disabledReason = "requires native posix test host")
            void first() {
            }
        }
        """, "first", '@DisabledOnOs(value = OS.WINDOWS, disabledReason = "requires native posix test host")', "mark"),
    "matlab": ("tests/testA.m", """\
        % Guards:
        % - src/a.m
        {file}function tests = testA
        tests = functiontests(localfunctions);
        end

        {case}function testFirst(testCase)
        {stray}testCase.assumeFail('requires native posix test host');
        end
        """, "testA/testFirst", "assumeFail('requires native posix test host')", 8),
}


UNNAMED = {"javascript": "describe('suite', () => {\n  test('first', () => {});\n});\n",
           "julia": '@testset "first $(1)" begin\nend\n'}


@pytest.mark.parametrize("language", HOSTS)
def test_a_test_host_comment_marks_a_file_or_a_case_and_the_reader_finds_its_skip(language):
    path, template, case, statement, where = HOSTS[language]
    reader = importlib.import_module(f"dev.tools._test_graph.languages.{language}.reader")
    mark = {"julia": "#", "r": "#", "fortran": "!", "matlab": "%"}.get(language, "//")
    other = "nt" if os.name == "posix" else "posix"

    def source(**slots):
        text = textwrap.dedent(template)
        for slot in ("file", "case", "stray"):
            line = f"{mark} Test host: {slots[slot]}\n" + ("\n" if slot == "file" else "") if slot in slots else ""
            text = text.replace("{" + slot + "}", line)
        return text.encode()

    whole = reader.file_marks(path, source(file=other), config={})
    assert whole["left_out"] and {key: found.host for key, found in whole["marks"].items()} == {path: other}
    one = reader.file_marks(path, source(case=other), config={})
    assert not one["left_out"] and {key: found.host for key, found in one["marks"].items()} == {f"{path}::{case}": other}
    assert reader.file_marks(path, source(), config={})["marks"] == {}
    for bad in ({"case": "windows"}, {"file": other, "case": other}, {"stray": other}):
        with pytest.raises(ValueError):
            reader.file_marks(path, source(**bad), config={})
    if language in UNNAMED:  # in the opening comments, directly above a case the driver names otherwise
        with pytest.raises(ValueError):
            reader.file_marks(path, f"{mark} Test host: {other}\n{UNNAMED[language]}".encode(), config={})

    observed = ({"kind": "mark"} if where == "mark" else
                {"kind": "call", "path": path, **({} if where is None else {"line": where})})
    phase = "setup" if where == "mark" else "call"
    node = f"{path}::{case}"
    assert reader.declared_skip(source(), node, HOST_REASON, phase, observed, config={}) == [(statement,)]
    other_reason = reader.declared_skip(source(), node, "another reason", phase, observed, config={})
    assert other_reason == ([(statement,)] if language == "julia" else None)  # Julia's skip keeps no reason


def test_plugin_names():
    graph_paths = importlib.import_module("dev.tools._test_graph.core.paths")
    languages = importlib.import_module("dev.tools._test_graph.languages")
    cases = {"matlab": ("testSteady.m", "SteadyTest.m", "setup_groundwater.m", "helper.m"),
             "javascript": ("series.test.js", "setup_groundwater.js", "test.js", "series.test.mjs"),
             "julia": ("test_series.jl", "setup_groundwater.jl", "series_test.jl", "test_series.py"),
             "rust": ("test_series.rs", "setup_groundwater.rs", "series_test.rs", "test_series.py"),
             "r": ("test-series.R", "setup_groundwater.R", "series-test.R", "test_series.R"),
             "c": ("test_series.c", "setup_groundwater.c", "series_test.c", "test_series.h"),
             "cpp": ("test_series.cpp", "setup_groundwater.cpp", "series_test.cpp", "test_series.hpp"),
             "fortran": ("test_series.f90", "setup_groundwater.f90", "series_test.f90", "test_series.F90"),
             "java": ("SeriesTest.java", "SetupGroundwater.java", "Series.java", "series.java")}
    expected = {"matlab": (True, True, False, False), "javascript": (True, False, False, False),
                "julia": (True, False, False, False), "rust": (True, False, False, False),
                "r": (True, False, False, False), "c": (True, False, False, False),
                "cpp": (True, False, False, False), "fortran": (True, False, False, False),
                "java": (True, False, False, False)}
    for name, files in cases.items():
        assert tuple(languages.test_files(name).test_name(file) for file in files) == expected[name]
    settings = {"matlab": {"tests": "tests/matlab"}}
    for file in ("+pkg/TestCase.m", "sub/@Foo/testBar.m"):
        assert graph_paths.test_plugin(f"tests/matlab/{file}", {"testsPrefix": "tests/", "plugins": settings}) is None
    assert graph_paths.test_plugin("tests/matlab/sub/testBar.m", {"testsPrefix": "tests/", "plugins": settings}) == "matlab"
    assert languages.test_files("javascript").declaration_extension == ".js"
    assert languages.test_files("julia").declaration_extension == ".jl"
    assert languages.test_files("rust").declaration_extension == ".rs"
    assert languages.test_files("r").declaration_extension == ".R"
    assert languages.test_files("c").declaration_extension == ".c"
    assert languages.test_files("fortran").declaration_extension == ".f90"
    assert languages.test_files("java").declaration_extension == ".java"


def _julia():
    return importlib.import_module("dev.tools._test_graph.languages.julia.runner")


def test_julia_manifest_rules(tmp_path):
    julia = _julia()
    stdlib = tmp_path / "stdlib"
    (stdlib / "Dates").mkdir(parents=True)
    root = tmp_path / "checkout"
    (root / "pkg").mkdir(parents=True)
    pinned = {"deps": {"JSON": [{"version": "1.0.0", "git-tree-sha1": "ab"}], "Dates": [{"version": "1.11.0"}],
                       "Mine": [{"path": "."}]}, "manifest_format": "2.1"}
    pins = julia.check_manifest(root, "pkg", pinned, stdlib)
    assert [name for name, _, _ in pins] == ["JSON"]
    for entry in ({"JSON": [{"version": "1.0.0"}]}, {"Dates": [{"repo-url": "https://example.invalid/x.git"}]}, {"Evil": [{"path": "../../elsewhere"}]},
                  {"Evil": [{"path": str(tmp_path / "elsewhere")}]}):
        with pytest.raises(ValueError):
            julia.check_manifest(root, "pkg", {"deps": entry, "manifest_format": "2.1"}, stdlib)


def test_julia_refuses_other_manifest_names(tmp_path):
    julia = _julia()
    for name in ("JuliaProject.toml", "JuliaManifest.toml", "Manifest-v1.13.toml", "LocalPreferences.toml"):
        tracked = {f"reference-model/julia/{name}": ("0" * 40, None)}
        with pytest.raises(ValueError):
            layer.refuse_files(tracked, [f"reference-model/julia/{n}" for n in julia._REFUSED_NAMES])


def test_julia_report_with_missing_case_is_failed(tmp_path):
    julia = _julia()
    runtime = {"bindir": "/opt/tool/bin", "version": "1.13.4"}
    text = (f"commit\t{COMMIT}\nruntime\t/opt/tool/bin\t1.13.4\nfile\ttest/a.jl\t{tmp_path / 'test/a.jl'}\n"
            "plan\ttest/a.jl\tone\nplan\ttest/a.jl\ttwo\ncase\ttest/a.jl\tone\tpassed\t0.1\nend\n")
    request = _request(tmp_path, ("test/a.jl",))
    evidence = julia.validate_report(text, request, {"r": 1}, runtime)
    assert layer.failed(evidence) == 1


def test_javascript_runner_refuses_other_node_majors(tmp_path, monkeypatch):
    node = importlib.import_module("dev.tools._test_graph.languages.javascript.runner")
    fake = tmp_path / "node"
    fake = place_program(fake, f"#!{sys.executable}\nprint('v24.1.0')\n")
    monkeypatch.setenv("CAIRN_NODE", str(fake))
    monkeypatch.setattr(sys, "platform", "darwin")
    with pytest.raises(ValueError):
        node.identity(tmp_path, config={"plugins": {"javascript": {"setup": "setup.js"}}})


def test_javascript_driver_keeps_a_failure_behind_a_repeated_name(tmp_path):
    import os
    import shutil
    import subprocess
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    driver = Path(layer.__file__).parent / "javascript" / "test_graph_javascript_runner.js"
    case = tmp_path / "same.test.js"
    case.write_text("import test from 'node:test';\ntest('same', () => {});\n"
                    "test('same', () => { throw new Error('later failure'); });\n")
    lines = layer.request_lines(COMMIT, tmp_path, driver, tmp_path / "setup.js", [("same.test.js", case)])
    read, write = os.pipe()
    child = subprocess.run([node, str(driver)], input=lines, capture_output=True, pass_fds=(write,),
                           env={**os.environ, "CAIRN_REPORT_FD": str(write)}, check=False)
    os.close(write)
    report = os.read(read, 1 << 20).decode()
    os.close(read)
    assert child.returncode == 0, child.stderr.decode()
    outcomes = {row[2]: row[3] for row in (line.split("\t") for line in report.splitlines()) if row[0] == "case"}
    assert outcomes == {"same": "passed", "same (2)": "failed"}


def test_run_child_reports_progress_and_echoes_output(tmp_path):
    seen, echoed = [], io.BytesIO()
    code, output, _ = process.run_child([sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'hello\\n')"], {}, tmp_path,
                                      {"seconds": 30, "output": 1 << 20}, watch=lambda: seen.append(1), echo=echoed)
    assert code == 0 and output == b"hello\n" and echoed.getvalue() == b"hello\n" and seen


def test_python_identity_hashes_its_runner_and_the_layer():
    from dev.tools._test_graph.core import config as graph_config
    root = repository_root(Path(__file__))
    python = importlib.import_module("dev.tools._test_graph.languages.python.runner")
    found = python.identity(root, config=graph_config.load_config(root / "dev/tools"))
    # The runner and layer hashes, plus the settings file, the tools' pytest and the project-Python stamp;
    # the watched-distribution part appears only when the table names some.
    assert set(found) - {"watched"} == {"launch_sha256", "process_sha256", "bridge_sha256", "interpreted_sha256",
                                        "settings", "pytest", "stamp"}
    from dev.tools._test_graph.languages import RUNNER_FILE_KEYS
    assert {key for key in found if key.endswith("_sha256")} <= RUNNER_FILE_KEYS  # the core keeps these apart


# ---------------------------------------------------------------------------
# R: packages, origins and the test folder (no R is needed)
# ---------------------------------------------------------------------------


def _r():
    return importlib.import_module("dev.tools._test_graph.languages.r.runner")


def _library(tmp_path, packages):
    """A fake R library whose packages hold the given metadata bytes; returns the library and the lock rows."""
    import hashlib
    library = tmp_path / "library"
    locked = []
    for name, version, data in packages:
        (library / name / "Meta").mkdir(parents=True)
        (library / name / "Meta" / "package.rds").write_bytes(data)
        locked.append((name, version, hashlib.sha256(data).hexdigest()))
    return library, sorted(locked)


def test_r_report_with_extra_lines_and_a_missing_case(tmp_path):
    r = _r()
    runtime = {"home": "/opt/r", "version": "R version 4.4.3"}
    text = (f"commit\t{COMMIT}\nruntime\t/opt/r\tR version 4.4.3\nfile\ttests/test-a.R\t{tmp_path / 'tests/test-a.R'}\n"
            "plan\ttests/test-a.R\tone\nplan\ttests/test-a.R\ttwo\ncase\ttests/test-a.R\tone\tpassed\t0.1\n"
            "package\tbase\t4.4.3\t/opt/r/library/base\norigin\tf\t/x/y.R\nend\n")
    evidence = r.validate_report(text.encode(), _request(tmp_path, ("tests/test-a.R",)), {"r": 1}, runtime)
    assert layer.failed(evidence) == 1
    assert r.split_report(text.encode())[1:] == ([("base", "4.4.3", "/opt/r/library/base")], [("f", "/x/y.R")])
    with pytest.raises(ValueError):
        r.validate_report(text.replace("R version 4.4.3", "R version 4.5.0").encode(),
                          _request(tmp_path, ("tests/test-a.R",)), {"r": 1}, runtime)


def _r_report_path(path):
    """Spell a scratch path as the R report requires, on the current drive."""
    path = Path(path)
    reported = path.as_posix()
    if os.name == "nt":
        reported = reported[len(path.drive):]
        assert Path(reported).resolve() == path.resolve()
    return reported


def test_r_records_the_loaded_packages_and_refuses_an_outside_source(tmp_path):
    r = _r()
    library, locked = _library(tmp_path, [("jsonlite", "2.0.0", b"a"), ("testthat", "3.2.3", b"b"),
                                          ("Matrix", "1.7-2", b"c")])
    locked = [row for row in locked if row[0] != "Matrix"]
    root = tmp_path / "checkout"
    (root / "R").mkdir(parents=True)
    (root / "R" / "solve.R").write_text("")
    tracked = {"R/solve.R": ("0" * 40, None)}
    loaded = [("jsonlite", "2.0.0", _r_report_path(library / "jsonlite")), ("testthat", "3.2.3", _r_report_path(library / "testthat"))]
    origins = [("solve", _r_report_path(root / "R" / "solve.R"))]
    original = r.check_loaded(root, tracked, library, loaded, origins, locked)
    assert r.check_loaded(root, tracked, library, list(reversed(loaded)), origins, locked) == original

    (tmp_path / "elsewhere" / "jsonlite" / "Meta").mkdir(parents=True)
    (tmp_path / "elsewhere" / "jsonlite" / "Meta" / "package.rds").write_bytes(b"a")
    outside = [("jsonlite", "2.0.0", _r_report_path(tmp_path / "elsewhere" / "jsonlite")), loaded[1]]
    make_symlink(library / "linked", tmp_path / "elsewhere" / "jsonlite", target_is_directory=True)
    linked = [("jsonlite", "2.0.0", _r_report_path(library / "linked")), loaded[1]]
    wrong_package = loaded + [("Matrix", "1.7-2", _r_report_path(library / "jsonlite"))]
    extra = loaded + [("Matrix", "1.7-2", _r_report_path(library / "Matrix"))]
    newer = [("jsonlite", "2.0.1", _r_report_path(library / "jsonlite")), loaded[1]]
    missing = loaded[:1]
    for bad in (outside, linked, wrong_package, loaded + loaded[:1]):
        with pytest.raises(ValueError):
            r.check_loaded(root, tracked, library, bad, origins, locked)
    for different in (extra, newer, missing):
        assert r.check_loaded(root, tracked, library, different, origins, locked) != original
    (library / "jsonlite" / "Meta" / "package.rds").write_bytes(b"changed")  # an upgrade in place
    assert r.check_loaded(root, tracked, library, loaded, origins, locked) != original
    (library / "jsonlite" / "Meta" / "package.rds").write_bytes(b"a")
    for function in ([("f", "/elsewhere/solve.R")], [("f", "<text>")], [("f", _r_report_path(root / "R" / "other.R"))]):
        with pytest.raises(ValueError):
            r.check_loaded(root, tracked, library, loaded, function, locked)


def test_r_package_list_rules():
    r = _r()
    good = b"package,version,sha256\nbase,4.4.3,aa\njsonlite,2.0.0,bb\n"
    assert [name for name, _, _ in layer.read_locked(good)] == ["base", "jsonlite"]
    for bad in (b"", b"package,version,sha256\n", b"name,version,sha256\nbase,4.4.3,aa\n",
                b"package,version,sha256\nbase,4.4.3,\n", b"package,version,sha256\nbase,4.4.3,aa\nbase,4.4.3,aa\n",
                b"package,version,sha256\nbase,4.4.3\n"):
        with pytest.raises(ValueError):
            layer.read_locked(bad)


def _host_setup(tmp_path):
    """A fake R library holding ``stats`` and a host folder holding ``jsonlite``; returns both and their lock data."""
    import hashlib
    library, locked = _library(tmp_path, [("stats", "4.4.3", b"s"), ("jsonlite", "2.0.0", b"unused")])
    shutil.rmtree(library / "jsonlite")  # the host package lives in the host folder only
    host = tmp_path / "host"
    (host / "jsonlite" / "Meta").mkdir(parents=True)
    (host / "jsonlite" / "Meta" / "package.rds").write_bytes(b"installed")
    tarball = hashlib.sha256(b"tarball").hexdigest()  # a host row pins the source tarball, not the installed file
    locked = [row for row in locked if row[0] == "stats"] + [("jsonlite", "2.0.0", tarball)]
    data = ("package,version,sha256,place\n" + "".join(
        f"{name},{version},{digest},{'host' if name == 'jsonlite' else 'library'}\n"
        for name, version, digest in locked)).encode()
    return library, host, data


def test_r_packages_load_only_from_the_place_packages_csv_names(tmp_path):
    r = _r()
    library, host, data = _host_setup(tmp_path)
    locked, places = layer.read_locked(data), layer.read_places(data)
    assert places == {"jsonlite": "host", "stats": "library"}
    root = tmp_path / "checkout"
    root.mkdir()
    loaded = [("jsonlite", "2.0.0", _r_report_path(host / "jsonlite")), ("stats", "4.4.3", _r_report_path(library / "stats"))]
    r.check_places(host, places)
    r.check_loaded(root, {}, library, loaded, [], locked, places, host)

    swapped = [("jsonlite", "2.0.0", _r_report_path(library / "stats")), loaded[1]]  # a listed host package from R's own folder
    for package, bad in (
        ("jsonlite", swapped),
        ("stats", [loaded[0], ("stats", "4.4.3", _r_report_path(host / "jsonlite"))]),
    ):
        with pytest.raises(ValueError) as refused:
            r.check_loaded(root, {}, library, bad, [], locked, places, host)
        assert package in str(refused.value)
    (host / "stats" / "Meta").mkdir(parents=True)  # a copy of R's own stats, metadata included, in the host folder
    (host / "stats" / "Meta" / "package.rds").write_bytes(b"s")
    with pytest.raises(ValueError) as refused:
        r.check_loaded(root, {}, library, [loaded[0], ("stats", "4.4.3", _r_report_path(host / "stats"))], [], locked, places, host)
    assert "stats" in str(refused.value)
    shutil.rmtree(host / "stats")
    with pytest.raises(ValueError) as refused:
        r.check_places(None, places)
    assert "packages.csv" in str(refused.value) and "jsonlite" in str(refused.value)
    with pytest.raises(ValueError):
        r.check_loaded(root, {}, library, loaded, [], locked, places, None)
    with pytest.raises(ValueError, match="place"):
        layer.read_places(b"package,version,sha256,place\nbase,4.4.3,aa,elsewhere\n")
    with pytest.raises(ValueError):
        layer.read_places(b"package,version,sha256,place\nbase,4.4.3,aa\n")


@pytest.mark.native("posix")
def test_r_project_library_is_checked_and_an_unset_setting_uses_r_library(tmp_path, monkeypatch):
    r = _r()
    library, host, data = _host_setup(tmp_path)
    root = tmp_path / "checkout"
    root.mkdir()
    entry = {"setup": "setup_groundwater.R"}
    config = {"plugins": {"r": entry}}
    monkeypatch.setattr(r.shared, "head_tracked", lambda _root: {})
    monkeypatch.setattr(r.shared, "committed_file", lambda *_: (None, data))
    program = {key: "x" for key in ("path", "version", "sha256", "version_sha256")}
    program["output"] = f"R version 4.4.3\n/opt/r\n{library}\n"
    with pytest.raises(ValueError) as refused:  # a host package, and nowhere to find it
        r._facts(root, config, program)
    assert "packages.csv" in str(refused.value) and "jsonlite" in str(refused.value)
    entry["library"] = str(host)
    facts = r._facts(root, config, program)
    assert facts["host_library"] == str(host.resolve())
    env = r._child(facts, tmp_path / "scratch", root, config, "driver")[1]
    assert env["R_LIBS_USER"] == str(host.resolve())
    for bad in (str(tmp_path / "missing"), "relative", f"{host}:{host}", str(root), ""):
        entry["library"] = bad
        with pytest.raises(ValueError):
            r._facts(root, config, program)
    # unset, with a list that names only R's own library: the identity gains no field and the child is as before
    del entry["library"]
    plain = b"package,version,sha256\nstats,4.4.3,aa\n"
    monkeypatch.setattr(r.shared, "committed_file", lambda *_: (None, plain))
    facts = r._facts(root, config, program)
    assert "host_library" not in facts
    assert r._child(facts, tmp_path / "scratch", root, config, "driver")[1]["R_LIBS_USER"] == str(tmp_path / "scratch" / "no-user-library")


def test_r_refuses_a_copy_without_packages_csv(tmp_path, monkeypatch):
    import subprocess
    r = _r()
    program = {"output": "R version 4.4.3\n/opt/r\n/opt/r/library\n"}
    monkeypatch.setattr(r.shared, "toolchain", lambda *_args, **_options: program)
    monkeypatch.setattr(sys, "platform", "darwin")
    root = tmp_path / "checkout"
    root.mkdir()
    (root / "setup_groundwater.R").write_text("")
    for command in (("init", "-q"), ("add", "."), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")):
        subprocess.run(("git", *command), cwd=root, check=True, capture_output=True)
    read = r.shared.committed_file
    missing = []
    def observe(project, tracked, name):
        if name not in tracked:
            missing.append(name)
        return read(project, tracked, name)
    monkeypatch.setattr(r.shared, "committed_file", observe)
    with pytest.raises(ValueError):
        r.identity(root, config={"plugins": {"r": {"setup": "setup_groundwater.R"}}, "toolFolder": "dev/tools"})
    assert len(missing) == 1 and Path(missing[0]).name == "packages.csv"


def test_r_allows_tracked_startup_and_test_folder_files_and_keeps_vanilla(tmp_path, monkeypatch):
    import subprocess

    r = _r()
    root = tmp_path / "checkout"
    path = "tests/test-a.R"
    library, [(name, version, digest)] = _library(tmp_path, [("base", "4.4.3", b"metadata")])
    language_dir = root / "dev/tools/_test_graph/languages"
    (language_dir / "r").mkdir(parents=True)
    (root / "tests").mkdir()
    for filename in ("launch.py", "interpreted.py", "r/runner.py", "r/test_graph_r_runner.R"):
        (language_dir / filename).write_text("")
    (root / "dev/tools/_test_graph/core").mkdir(parents=True)
    (root / "dev/tools/_test_graph/core/process.py").write_text("")
    for filename in (path, "setup_groundwater.R", ".Rprofile", ".Renviron", "Makevars",
                     "tests/helper-cases.R", "tests/setup-x.R", "tests/teardown.R"):
        (root / filename).write_text("")
    (root / "packages.csv").write_text(f"package,version,sha256\n{name},{version},{digest}\n")
    for command in (("init", "-q"), ("add", "."), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")):
        subprocess.run(("git", *command), cwd=root, check=True, capture_output=True)
    runtime = {"path": "/opt/r/bin/Rscript", "version": "R version 4.4.3"}
    program = {**runtime, "sha256": "x", "version_sha256": "x",
               "output": f"{runtime['version']}\n/opt/r\n{library}\n"}
    monkeypatch.setattr(r.shared, "toolchain", lambda *_args, **_options: program)
    monkeypatch.setattr(sys, "platform", "darwin")

    def child(argv, env, _cwd, _limits, *, stdin, **_options):
        assert argv[1] == "--vanilla"
        assert not Path(env["R_LIBS_USER"]).exists()
        commit = next(line.split("\t")[1] for line in stdin.decode().splitlines() if line.startswith("commit\t"))
        report = _lines(root, name=path, planned=("one",), cases=(("one", "passed"),),
                        runtime={**runtime, "path": "/opt/r"}, commit=commit,
                        extra=f"package\t{name}\t{version}\t{_r_report_path(library / name)}\n")
        return 0, b"", report.encode()

    monkeypatch.setattr(process, "run_child", child)
    entry = {"setup": "setup_groundwater.R", "tests": "tests"}
    config = {"plugins": {"r": entry}, "toolFolder": "dev/tools", "testsPrefix": "tests/"}
    status, evidence = r.run(root, [path], config=config)
    assert status == 0 and _outcomes(evidence, path) == {"one": "passed"}


# ---------------------------------------------------------------------------
# Rust: cargo output, metadata and sources (no toolchain is needed)
# ---------------------------------------------------------------------------


def _rust():
    return importlib.import_module("dev.tools._test_graph.languages.rust.runner")


PLAN = ["one", "two"]
RUN = ("running 2 tests\ntest one ... ok\ntest two ... ok\n\n"
       "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.50s\n")


def test_rust_run_output_must_agree_with_its_plan():
    rust = _rust()
    rows, seconds = rust.parse_run(RUN, PLAN, 0)
    assert rows == [("one", "passed", None), ("two", "passed", None)] and seconds == 0.5
    failed = RUN.replace("two ... ok", "two ... FAILED").replace("ok. 2 passed; 0 failed", "FAILED. 1 passed; 1 failed")
    failed = failed.replace("\n\ntest result", "\n\nfailures:\n\n---- two stdout ----\ntest fake ... ok\n\nfailures:\n    two\n\ntest result")
    assert rust.parse_run(failed, PLAN, 101)[0] == [("one", "passed", None), ("two", "failed", None)]
    ignored = RUN.replace("two ... ok", "two ... ignored, why").replace("2 passed; 0 failed; 0 ignored", "1 passed; 0 failed; 1 ignored")
    assert rust.parse_run(ignored, PLAN, 0)[0] == [("one", "passed", None), ("two", "incomplete", "why")]


@pytest.mark.parametrize("defect", ["killed", "count", "foreign-case", "repeated-case", "second-result", "result-from-a-test",
                                    "exit-code", "wrong-totals", "case-for-a-hidden-failure"])
def test_rust_bad_run_output_is_refused(defect):
    rust = _rust()
    text, code = RUN, 0
    if defect == "killed":
        text = RUN.split("\ntest result")[0]
    elif defect == "count":
        text = RUN.replace("running 2 tests", "running 3 tests")
    elif defect == "foreign-case":
        text = RUN.replace("test two ... ok", "test ghost ... ok")
    elif defect == "repeated-case":
        text = RUN.replace("test two ... ok", "test one ... ok")
    elif defect == "second-result":
        text = RUN.replace("test one ... ok", "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\ntest one ... ok")
    elif defect == "result-from-a-test":
        text = RUN + "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
    elif defect == "exit-code":
        code = 101
    elif defect == "wrong-totals":
        text = RUN.replace("2 passed", "1 passed")
    elif defect == "case-for-a-hidden-failure":  # a test prints its own "ok" line for a case that failed
        text = RUN.replace("test two ... ok", "test two ... FAILED\ntest two ... ok").replace("2 passed; 0 failed", "1 passed; 1 failed")
        code = 101
    with pytest.raises(ValueError):
        rust.parse_run(text, PLAN, code)


def test_rust_list_output():
    rust = _rust()
    assert rust.parse_list("one: test\ntwo: test\n\n2 tests, 0 benchmarks\n") == PLAN
    for bad in ("", "one: test\n\n2 tests, 0 benchmarks\n", "one: test\nrunning 1 test\n\n1 test, 0 benchmarks\n",
                "one: benchmark\n\n1 test, 1 benchmarks\n"):
        with pytest.raises(ValueError):
            rust.parse_list(bad)


def _metadata(tmp_path, *, kind="test", source=None, home=None, extra=()):
    """A cargo metadata document for a copy at ``tmp_path/checkout`` with one registry crate."""
    root = tmp_path / "checkout"
    home = home or tmp_path / "home"
    crate = home / "registry" / "src" / "index" / "dep-1.0.0"
    crate.mkdir(parents=True, exist_ok=True)
    own = {"id": "own 0.0.0", "name": "own", "version": "0.0.0", "source": None,
           "manifest_path": str(root / "Cargo.toml"),
           "targets": [{"name": "test_a", "kind": [kind], "src_path": str(source or root / "tests" / "test_a.rs")}]}
    dep = {"id": "dep 1.0.0", "name": "dep", "version": "1.0.0", "source": "registry+https://github.com/rust-lang/crates.io-index",
           "manifest_path": str(crate / "Cargo.toml"), "targets": [{"name": "build-script-build", "kind": ["custom-build"], "src_path": "build.rs"}]}
    return {"workspace_root": str(root), "workspace_members": ["own 0.0.0"], "packages": [own, dep, *extra]}, root, home


LOCK = {"package": [{"name": "own", "version": "0.0.0"},
                    {"name": "dep", "version": "1.0.0", "source": "registry+https://github.com/rust-lang/crates.io-index",
                     "checksum": "ab"}]}


def test_rust_metadata_rules(tmp_path):
    rust = _rust()
    metadata, root, home = _metadata(tmp_path)
    requested = root / "tests" / "test_a.rs"
    assert rust.check_metadata(metadata, LOCK, root, "", home, requested) == "test_a"
    # a [[test]] entry that makes another file run under the requested name
    other, _, _ = _metadata(tmp_path, source=root / "tests" / "test_b.rs")
    with pytest.raises(ValueError):
        rust.check_metadata(other, LOCK, root, "", home, requested)
    # a build script or procedural macro of the copy itself
    for kind in ("custom-build", "proc-macro"):
        evil, _, _ = _metadata(tmp_path)
        evil["packages"][0]["targets"].append({"name": "x", "kind": [kind], "src_path": str(root / "build.rs")})
        with pytest.raises(ValueError):
            rust.check_metadata(evil, LOCK, root, "", home, requested)
    # a path or git dependency, a registry crate without a checksum, a package set that differs from the lock
    pathdep = {"id": "p 0.1.0", "name": "p", "version": "0.1.0", "source": None, "manifest_path": "/elsewhere/Cargo.toml", "targets": []}
    gitdep = {**pathdep, "source": "git+https://example.invalid/p"}
    for extra in (pathdep, gitdep):
        evil, _, _ = _metadata(tmp_path, extra=[extra])
        with pytest.raises(ValueError):
            rust.check_metadata(evil, LOCK, root, "", home, requested)
    unsummed = {"package": [LOCK["package"][0], {**LOCK["package"][1], "checksum": None}]}
    with pytest.raises(ValueError):
        rust.check_metadata(metadata, unsummed, root, "", home, requested)
    with pytest.raises(ValueError):
        rust.check_metadata(metadata, {"package": LOCK["package"][:1]}, root, "", home, requested)
    # a workspace root above the copy, and a crate unpacked outside the host folder
    metadata["workspace_root"] = str(tmp_path)
    with pytest.raises(ValueError):
        rust.check_metadata(metadata, LOCK, root, "", home, requested)
    metadata["workspace_root"] = str(root)
    metadata["packages"][1]["manifest_path"] = str(tmp_path / "elsewhere" / "Cargo.toml")
    with pytest.raises(ValueError):
        rust.check_metadata(metadata, LOCK, root, "", home, requested)


def test_rust_manifest_rules():
    rust = _rust()
    rust.check_manifest({"package": {"name": "x"}, "lib": {"path": "src/lib.rs"}, "dependencies": {"serde_json": "1"}})
    for bad in ({"package": {"name": "x", "build": "evil.rs"}}, {"patch": {"crates-io": {}}}, {"replace": {}},
                {"test": [{"name": "a", "path": "tests/a.rs", "harness": False}]}, {"lib": {"harness": False}}):
        with pytest.raises(ValueError):
            rust.check_manifest(bad)


def test_rust_refuses_cargo_configuration_the_disk_would_read(tmp_path):
    rust = _rust()
    root = tmp_path / "checkout"
    (root / "copy").mkdir(parents=True)
    rust.refuse_cargo_config(root, "copy")
    (tmp_path / "probe").mkdir()
    insensitive = (tmp_path / "PROBE").exists()  # on a case-sensitive disk .CARGO is a different name
    for place in (root / ".CARGO", root / "copy" / ".cargo"):
        if place.name == ".CARGO" and not insensitive:
            continue
        place.mkdir()
        with pytest.raises(ValueError):
            rust.refuse_cargo_config(root, "copy")
        place.rmdir()
    (tmp_path / ".cargo").mkdir()  # above the checkout only a configuration file counts
    rust.refuse_cargo_config(root, "copy")
    (tmp_path / ".cargo" / "config.toml").write_text("")
    with pytest.raises(ValueError):
        rust.refuse_cargo_config(root, "copy")
    tracked = {"copy/build.rs": ("0" * 40, None), "rust-toolchain.toml": ("0" * 40, None), "x/.CARGO/config.toml": ("0" * 40, None)}
    for name in tracked:
        with pytest.raises(ValueError):
            layer.refuse_files({name: tracked[name]}, rust._FORBIDDEN)


@pytest.mark.native("posix")
def test_rust_host_folder_holds_no_cargo_configuration(tmp_path, monkeypatch):
    rust = _rust()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("CAIRN_CARGO_HOME", str(home))
    assert rust._cargo_home(tmp_path / "checkout") == home.resolve()
    (home / "Config.toml").write_text("")
    with pytest.raises(ValueError):
        rust._cargo_home(tmp_path / "checkout")


def test_rust_compiled_sources_must_lie_in_the_checkout_or_the_crates(tmp_path):
    rust = _rust()
    root, home, target = tmp_path / "checkout", tmp_path / "home", tmp_path / "target"
    (home / "registry" / "src").mkdir(parents=True)
    target.mkdir()
    (target / "a.d").write_text(f"{root}/tests/a: tests/a.rs tests/../setup.rs\n\ntests/a.rs:\ntests/../setup.rs:\n"
                                f"{home}/registry/src/i/dep/lib.rs:\n{target}/out/private.rs:\n# env-dep:X=1\n")
    sources = rust.dependency_sources(target, root)
    assert [source.name for source in sources] == ["a.rs", "setup.rs", "lib.rs", "private.rs"]
    rust.check_sources(sources, root, home, target)
    (target / "b.d").write_text("x: tests/../../elsewhere.rs\n\ntests/../../elsewhere.rs:\n")
    with pytest.raises(ValueError):
        rust.check_sources(rust.dependency_sources(target, root), root, home, target)


def test_a_test_file_is_named_by_its_path_and_settings_without_reading_it():
    graph_paths = importlib.import_module("dev.tools._test_graph.core.paths")
    config = {"testsPrefix": "tests/", "plugins": {"matlab": {"tests": "tests/matlab"}, "python": {"tests": "tests"}}}
    assert graph_paths.is_test_file("tests/matlab/testAbsent.m", config)       # no such file is read
    assert graph_paths.is_test_file("tests/test_absent.py", config)
    assert not graph_paths.is_test_file("tests/test_absent.py", {"testsPrefix": "tests/",
                                                                 "plugins": {"matlab": {"tests": "tests/matlab"}}})
    assert not graph_paths.is_test_file("tests/matlab/+pkg/testAbsent.m", config)
    assert not graph_paths.is_test_file("src/test_absent.py", config)


@pytest.mark.parametrize("name", ["", "a//b", "./a", "a/../b", "a\\b", "c:a", "missing", "folder", "linked",
                                  "through/plain"])
def test_a_native_input_is_a_plain_file_reached_through_plain_folders(tmp_path, name):
    root = tmp_path / "checkout"
    (root / "folder").mkdir(parents=True)
    (root / "plain").write_text("x\n")
    make_symlink(root / "linked", root / "plain")
    make_symlink(root / "through", root / "folder", target_is_directory=True)
    (root / "folder" / "plain").write_text("x\n")
    assert layer.plain_file(root, "plain") == root / "plain"
    assert layer.plain_file(root, "folder/plain") == root / "folder" / "plain"
    with pytest.raises(ValueError):
        layer.plain_file(root, name)


def test_a_native_runner_interface_keeps_its_own_functions_and_adds_the_shared_fold():
    identity, run = (lambda root, *, config: None), (lambda root, paths, *, config, **options: (0, {}))
    names = layer.interface(identity, run)
    assert names["reports_runtime"] is True and names["identity"] is identity and names["run"] is run
    raw = {"files": {"tests/a.test": {"collected": ["one"], "outcomes": {
        "one": {"passed": True, "failed": False, "incomplete": False, "duration": 0.5}}}}}
    assert names["fold"](Path("."), ["tests/a.test"], 0, raw, config={}) == layer.fold(raw)
    assert layer.interface(identity, run, live_progress=True)["live_progress"] is True


def test_an_installed_r_package_checksum_is_its_metadata_digest_or_empty(tmp_path):
    import hashlib

    r = _r()
    package = tmp_path / "library" / "stats"
    (package / "Meta").mkdir(parents=True)
    (package / "Meta" / "package.rds").write_bytes(b"metadata")
    assert r.package_checksum(package) == hashlib.sha256(b"metadata").hexdigest()
    assert r.package_checksum(tmp_path / "library" / "absent") == ""
    linked = tmp_path / "library" / "linked"
    (linked / "Meta").mkdir(parents=True)
    make_symlink(linked / "Meta" / "package.rds", package / "Meta" / "package.rds")
    assert r.package_checksum(linked) == ""


def test_the_r_library_setting_is_checked_by_its_spelling_alone():
    r = _r()
    r.validate_settings({})
    if os.name != "nt":
        r.validate_settings({"library": "/no/such/folder"})          # the folder is not opened
    for value in ("relative/library", "//server/share", "\\\\server\\share", "", "/a:b", "line\nbreak", 7):
        with pytest.raises(ValueError):
            r.validate_settings({"library": value})
