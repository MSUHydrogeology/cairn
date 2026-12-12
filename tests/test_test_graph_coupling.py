"""The graph's coupling report: which tests reach a project file's private names, and which lack a guard list.

Guards:
- dev/tools/_test_graph/core/coupling.py
- dev/tools/_test_graph/core/cli.py
- dev/tools/_test_graph/core/coverage.py::report
- dev/tools/_test_graph/core/select.py::build_index
- dev/tools/_test_graph/core/select.py::read_revision
- dev/tools/_test_graph/core/select.py::read_worktree
- dev/tools/_test_graph/core/select.py::select_tests
- dev/tools/_test_graph/core/select.py::result_keys
- dev/tools/_test_graph/languages/python/reader.py
- dev/tools/_test_graph/languages/matlab/reader.py
- dev/tools/_test_graph/languages/c/reader.py
- dev/tools/_test_graph/languages/cpp/reader.py
- dev/tools/_test_graph/languages/javascript/reader.py
- dev/tools/_test_graph/languages/r/reader.py
- dev/tools/_test_graph/languages/rust/reader.py
- dev/tools/_test_graph/languages/java/reader.py
- dev/tools/_test_graph/languages/fortran/reader.py
- dev/tools/_test_graph/languages/julia/reader.py
- dev/tools/_test_graph/languages/scan.py::Language
- dev/tools/_test_graph/languages/scan.py::Reader.summarize
- dev/tools/_test_graph/languages/scan.py::source_lines

Whole-file guard reasons:
dev/tools/_test_graph/core/coupling.py -- every case runs the report through the one command and reads its output.
dev/tools/_test_graph/core/cli.py -- the cases call the `coupling` verb through the parser, with and without `--strict`.
dev/tools/_test_graph/languages/python/reader.py -- the report counts names from the facts this reader gives; a change to its public rule changes the counts.
dev/tools/_test_graph/languages/matlab/reader.py -- the not-checked case reads a MATLAB test through this reader.
dev/tools/_test_graph/languages/c/reader.py -- the report distinguishes direct source includes from header links.
dev/tools/_test_graph/languages/cpp/reader.py -- the report distinguishes direct source includes from header links.
dev/tools/_test_graph/languages/javascript/reader.py -- selection and coupling use this reader's import order and visibility.
dev/tools/_test_graph/languages/r/reader.py -- selection and coupling use this reader's source links and visibility.
dev/tools/_test_graph/languages/rust/reader.py -- the partial Rust row uses its library and test reference facts.
dev/tools/_test_graph/languages/java/reader.py -- the report uses both its visibility facts and completed type links.
dev/tools/_test_graph/languages/fortran/reader.py -- the report uses its visibility facts and completed module links.
dev/tools/_test_graph/languages/julia/reader.py -- the report reads module visibility and local links from this reader.

Promises:
- Advisory mode exits 0 and strict mode exits 1 when a test reaches a private name, lacks a guard list or cannot be read.
- An unreadable imported source gives no private reach count and makes strict mode fail.
- A test reaches a private name only through a name its target file defines and its reader does not list as public.
- A fixture or helper under the tests root, a test in a nested repository or virtual environment and a `test_*.py` tool outside the tests root are not reported.
- For each language whose reader states what is public (python, c, cpp, java, javascript, julia, r), a test that reaches one private and one public name of a project file, and one name the file does not define, has a private reach of one.
- A language whose reader does not say which names are private prints "private reach not checked" and no number, and the other languages still report.
- Known links of a partial test still select it and its saved key remains comparable. An unreadable test or required input prevents reuse for that test.
- The report starts no test and changes no file.
"""
import io
import json
import os
import subprocess

import pytest

from dev.tools._test_graph.core import cli, select
from tests._windows_programs import make_symlink

TABLE = """[tool.test_graph]
roots = [{path = "tests", kind = "tests"}, {path = "lib", kind = "code"}, {path = "dev", kind = "code"}]
root_files = []
pytest_config = "pyproject.toml"
watched_distributions = []
canary_folders = ["unit"]
broad_folders = []
reexport_module = ""
dispatch_file = ""
dispatch_prefix = ""
skip_marker = ""
skip_folder = ""
skip_plugin = ""
guard_marker = ""
program_folders = []
home_files = []
deps_skip_extras = []
deps_skip_packages = []
programs = []
"""
MATLAB_TABLE = """
[tool.test_graph.plugins.matlab]
tests = "tests"
setup = "setup.m"
canaries = ["tests/testCanary.m"]
"""
GUARDED = '"""Fixture.\n\nGuards:\n- lib/mod.py\n"""\n'
MODULE = (
    "def shown():\n    return 1\n\n\ndef _hidden():\n    return 2\n\n\ndef __getattr__(name):\n    return name\n\n\n"
    "class Box:\n    def put(self):\n        pass\n\n    def _store(self):\n        pass\n"
)
REACH = (
    GUARDED + "from lib import mod\nfrom lib.mod import Box, _hidden, shown\n\n_hidden()\nmod._hidden()\nmod._hidden()\n"
    "mod.shown()\nmod.__getattr__('x')\nmod._absent()\nBox._store\nshown()\n"
)


def _git(root, *args):
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
         *args], cwd=root, check=True, capture_output=True)


def _project(tmp_path, files, matlab=False):
    """Write a repository from ``{path: text}``, with the graph table, and commit it."""
    root = tmp_path / "project"
    root.mkdir(parents=True)
    layout = {
        "pyproject.toml": TABLE + (MATLAB_TABLE if matlab else ""),
        "lib/__init__.py": "", "lib/mod.py": MODULE,
        "tests/unit/test_canary.py": GUARDED + "import lib\n", "dev/tools/run.py": "VALUE = 1\n", **files,
    }
    for path, text in layout.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    _git(root, "init", "-q")
    _git(root, "add", "-f", "-A")
    _git(root, "commit", "-qm", "fixture")
    return root


def _run(root, *args):
    out, err = io.StringIO(), io.StringIO()
    status = cli.main(["coupling", *args], out, err, root)
    rows = {}
    for line in out.getvalue().splitlines():
        if line.startswith("{") and "language" in line:
            row = json.loads(line)
            rows[row["path"]] = row
    return status, rows, out.getvalue(), err.getvalue()


def _assert_partial(root, rows, report, path, owners=(), *, settled=()):
    assert rows[path]["private_reach"] is None and f"partial:{path}" in report
    config = select.load_config(root)
    tree, ids = select.read_worktree(root, config)
    keys = select.result_keys(tree, ids, config)
    assert not select.key_mismatch(keys[path], keys[path])
    for owner in owners:
        selected = _select_promise_edit(tree, config, owner)
        assert path in selected
        assert set(settled).isdisjoint(selected)


def _select_promise_edit(tree, config, owner):
    edited = {**tree, owner: tree[owner].replace(b"Version one.", b"Version two.")}
    return select.select_tests(tree, edited, config)["selected"]


def _assert_refusals(root, test, required):
    config = select.load_config(root)
    independent = "tests/unit/test_canary.py"
    for refused in (test, required):
        source = root / refused
        original = source.read_bytes()
        source.write_bytes(b"\0")
        tree, ids = select.read_worktree(root, config)
        keys = select.result_keys(tree, ids, config)
        assert select.key_mismatch(keys[test], keys[test])
        assert not select.key_mismatch(keys[independent], keys[independent])
        source.write_bytes(original)


def test_the_fixture_project_reports_the_written_counts_and_dunder_names_stay_public(tmp_path):
    root = _project(tmp_path, {"tests/test_reach.py": REACH, "tests/test_bare.py": "from lib import mod\nmod._hidden()\n"})
    status, rows, text, _ = _run(root)
    assert status == 0
    # `_hidden` (imported and by attribute: one name) and the private method `Box._store`; the dunder
    # `__getattr__` is public and `_absent` is not defined by the file.
    assert rows["tests/test_reach.py"]["private_reach"] == 2
    assert rows["tests/test_bare.py"] == {
        "language": "python", "missing_promises": True, "path": "tests/test_bare.py", "private_reach": 1}
    assert rows["tests/unit/test_canary.py"]["private_reach"] == 0
    assert "markdown: not applicable" in text


def test_advisory_exits_zero_and_strict_exits_one_on_each_kind_of_finding(tmp_path):
    clean = _project(tmp_path / "a", {"tests/test_ok.py": GUARDED + "from lib import mod\nmod.shown()\n"})
    assert _run(clean, "--strict")[0] == 0
    reach = _project(tmp_path / "b", {"tests/test_r.py": GUARDED + "from lib import mod\nmod._hidden()\n"})
    assert (_run(reach)[0], _run(reach, "--strict")[0]) == (0, 1)
    bare = _project(tmp_path / "c", {"tests/test_b.py": "from lib import mod\nmod.shown()\n"})
    assert (_run(bare)[0], _run(bare, "--strict")[0]) == (0, 1)
    broken = _project(tmp_path / "d", {"tests/test_broken.py": "def broken(:\n"})
    status, _, text, _ = _run(broken, "--strict")
    assert status == 1 and "Scan failures:" in text and _run(broken)[0] == 0


def test_failures_name_the_file_with_an_escaped_name(tmp_path):
    name = "test_line break.py"
    root = _project(tmp_path, {f"tests/{name}": "def broken(:\n"})
    _, _, text, _ = _run(root)
    failure = text.split("Scan failures:\n", 1)[1]
    assert json.dumps("unreadable:tests/" + name, ensure_ascii=True) in failure
    assert " " not in text


def test_an_unreadable_import_is_incomplete_and_strict_fails(tmp_path):
    root = _project(tmp_path, {"lib/mod.py": "def broken(:\n", "tests/test_import.py": GUARDED + "from lib import mod\nmod.shown()\n"})
    status, rows, text, _ = _run(root, "--strict")
    assert status == 1 and rows["tests/test_import.py"]["private_reach"] is None
    assert '"unreadable:lib/mod.py"' in text and _run(root)[0] == 0


def test_python_keeps_conditional_reexports_and_literal_dynamic_imports(tmp_path):
    partial = "tests/test_dynamic.py"
    facade = "tests/test_facade.py"
    settled = "tests/test_external.py"
    first, second = "lib/first.py", "lib/second.py"
    owner = '"""Promises:\n- Version one.\n"""\n\ndef shown():\n    return 1\n'
    files = {
        first: owner, second: owner,
        "lib/facade.py": ("if condition:\n    from .first import shown as entry\n"
                          "else:\n    from .second import shown as entry\n"),
        "lib/required.py": "VALUE = 1\n",
        partial: (GUARDED.replace("lib/mod.py", "lib/required.py") + "from importlib import import_module\n"
                  "module = import_module('lib.first')\nmodule.shown()\nimport_module(computed_name)\n"),
        facade: GUARDED + "from lib.facade import entry\nentry()\n",
        settled: GUARDED + "import sys\n",
    }
    root = _project(tmp_path, files)
    _, rows, report, _ = _run(root)
    assert rows[settled]["private_reach"] == 0
    _assert_partial(root, rows, report, partial, (first,), settled=(settled,))
    config = select.load_config(root)
    tree, _ = select.read_worktree(root, config)
    for owner in (first, second):
        assert facade in _select_promise_edit(tree, config, owner)
    _assert_refusals(root, partial, "lib/required.py")


def test_helpers_nested_trees_and_tools_outside_the_tests_root_are_not_reported(tmp_path):
    files = {
        "tests/helper.py": "def _secret():\n    pass\n",
        "tests/test_uses_helper.py": GUARDED + "import helper\nfrom tests import helper as h\nh._secret()\n",
        "tests/wt/.git": "gitdir: elsewhere\n", "tests/wt/test_copy.py": "from lib import mod\nmod._hidden()\n",
        "tests/env/pyvenv.cfg": "", "tests/env/test_copy.py": "from lib import mod\nmod._hidden()\n",
        "dev/tools/test_tool.py": "from lib import mod\nmod._hidden()\n",
    }
    root = _project(tmp_path, files)
    _, rows, _, _ = _run(root)
    assert rows["tests/test_uses_helper.py"]["private_reach"] == 0
    assert set(rows) == {"tests/test_uses_helper.py", "tests/unit/test_canary.py"}


def test_a_language_that_cannot_say_what_is_private_prints_no_number_and_others_still_report(tmp_path):
    files = {
        "setup.m": "function setup\nend\n", "tests/testCanary.m": "% Guards:\n% - lib/mod.py\nr = eval(code);\n",
        "tests/test_r.py": GUARDED + "from lib import mod\nmod._hidden()\n",
    }
    root = _project(tmp_path, files, matlab=True)
    status, rows, text, _ = _run(root)
    assert status == 0
    assert rows["tests/test_r.py"]["private_reach"] == 1
    matlab = rows["tests/testCanary.m"]
    assert matlab["language"] == "matlab" and matlab["private_reach"] is None and matlab["missing_promises"] is False
    assert "matlab: 1 test file(s); private reach not checked" in text


def test_the_report_writes_no_file_and_starts_no_test(tmp_path):
    root = _project(tmp_path, {"tests/test_probe.py": GUARDED + "open('ran', 'w')\n"})
    before = sorted(str(path.relative_to(root)) for path in root.rglob("*") if ".git" not in path.parts)
    assert _run(root)[0] == 0
    after = sorted(str(path.relative_to(root)) for path in root.rglob("*") if ".git" not in path.parts)
    assert before == after and not (root / "ran").exists()
    assert subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout == ""
    assert not os.path.lexists(root / "tests" / "__pycache__")


# language: (plugin folder, setup file, setup text, code file, code text, test file, test text, counted)
_LANGUAGES = {
    "c": ("c", "setup.c", "// setup\n", "lib/lib.c",
          "// Promises:\n// - x\nstatic int hidden(void) { return 1; }\nint shown(void) { return 2; }\n",
          "tests/c/test_lib.c",
          "// Guards:\n// - lib/lib.c\n#include \"../../lib/lib.c\"\nstatic int other(void) { return 0; }\nint main(void) { return hidden() + shown() + other(); }\n",
          True),
    "cpp": ("cpp", "setup.cpp", "// setup\n", "lib/lib.cpp",
            "// Promises:\n// - x\nstatic int hidden() { return 1; }\nint shown() { return 2; }\n",
            "tests/cpp/test_lib.cpp",
            "// Guards:\n// - lib/lib.cpp\n#include \"../../lib/lib.cpp\"\nstatic int other(void) { return 0; }\nint main() { return hidden() + shown() + other(); }\n",
            True),
    "javascript": ("javascript", "setup.js", "// setup\n", "lib/lib.js",
                   "// Promises:\n// - x\nexport function shown() { return 1; }\nfunction hidden() { return 2; }\n",
                   "tests/javascript/lib.test.js",
                   "// Guards:\n// - lib/lib.js\nimport * as lib from \"../../lib/lib.js\";\nlib.shown(); lib.hidden(); lib.other();\n",
                   True),
    "r": ("r", "setup.R", "# setup\n", "lib/lib.R",
          "# Promises:\n# - x\nshown <- function() 1\n.hidden <- function() 2\n",
          "tests/r/test-lib.R",
          "# Guards:\n# - lib/lib.R\nsource(\"../../lib/lib.R\")\nshown(); .hidden(); other()\n", True),
    "fortran": ("fortran", "setup.f90", "! setup\n", "lib/lib.f90",
                "! Promises:\n! - x\nmodule lib\nprivate\npublic :: &\n & shown\n"
                "integer, public :: value = 1\ninterface\nmodule subroutine hidden()\nend subroutine hidden\n"
                "module subroutine shown()\nend subroutine shown\nmodule subroutine other_call()\nend subroutine other_call\nend interface\nend module lib\n",
                "tests/fortran/test_lib.f90", "! Guards:\n! - lib/lib.f90\nsubmodule (lib) test_lib\nuse other, only: other_entry => other_call\ncontains\n"
                "module procedure hidden\nend procedure hidden\nmodule procedure shown\nend procedure shown\n"
                "subroutine exercise()\ncall hidden()\ncall shown()\ncall other_entry()\nend subroutine exercise\nend submodule test_lib\n", True),
    "java": ("java", "Setup.java", "// setup\n", "lib/Lib.java", "// Promises:\n// - x\npublic class Lib { static void call() {} }\nclass Hidden { static void call() {} }\n",
             "tests/java/LibTest.java", "// Guards:\n// - lib/Lib.java\npublic class LibTest { Lib a; Hidden b; int other; }\n", True),
    "julia": ("julia", "setup.jl", "# setup\n", "lib/lib.jl",
              "# Promises:\n# - x\nmodule Lib\nexport shown\npublic declared\nshown() = 1\ndeclared() = 3\nhidden() = 2\nend\n",
              "tests/julia/test_lib.jl",
              '# Guards:\n# - lib/lib.jl\ninclude("../../lib/lib.jl")\ninclude(joinpath(@__DIR__, "..", "..", "setup.jl"))\nusing .Lib\nLib.shown(); Lib.declared(); Lib.hidden(); Lib.absent()\n', True),
    "matlab": ("matlab", "setup.m", "function setup\nend\n", "lib/lib.m",
               "% Promises:\n% - x\nfunction r = lib()\nr = 1;\nend\n",
               "tests/matlab/testLib.m", "% Guards:\n% - lib/lib.m\nr = lib();\n", True),
    "rust": ("rust", "setup.rs", "// setup\n", "lib/lib.rs", "// Promises:\n// - x\npub fn shown() {}\nfn hidden() {}\n",
             "tests/rust/test_lib.rs", "// Guards:\n// - lib/lib.rs\nfn t() { shown(); hidden(); }\n", False),
}


def test_matlab_subclass_source_access(tmp_path):
    table = '\n[tool.test_graph.plugins.matlab]\ntests = "tests/matlab"\nsetup = "setup.m"\ncanaries = ["tests/matlab/testChild.m"]\n'
    files = {
        'setup.m': 'function setup\nend\n',
        'lib/Base.m': 'classdef Base\n% Promises:\n% - Base methods.\nmethods\nfunction open(obj)\nend\nend\nmethods (Access = protected)\nfunction guarded(obj)\nend\nfunction close(obj)\nend\nend\nmethods (Access = private)\nfunction secret(obj)\nend\nend\nend\n',
        'lib/Thing.m': 'classdef Thing\nmethods\nfunction close(obj)\nend\nend\nend\n',
        'tests/matlab/testChild.m': 'classdef testChild < Base\n% Guards:\n% - lib/Base.m\nmethods\nfunction check(obj)\nobj.guarded();\nobj.open();\nend\nend\nend\n',
        'tests/matlab/testPrivate.m': 'classdef testPrivate < Base\n% Guards:\n% - lib/Base.m\nmethods\nfunction check(obj)\nobj.secret();\nend\nend\nend\n',
        'tests/matlab/testShadow.m': 'classdef testShadow < Base\n% Guards:\n% - lib/Base.m\nmethods\nfunction check(obj)\nobj = struct();\nobj.guarded();\nend\nend\nend\n',
        'lib/Middle.m': 'classdef Middle < Base\nend\n',
        'tests/matlab/testDeep.m': 'classdef testDeep < Middle\n% Guards:\n% - lib/Base.m\nmethods\nfunction check(obj)\nobj.guarded();\nend\nend\nend\n',
        'tests/matlab/testBareClose.m': 'classdef testBareClose < Base\n% Guards:\n% - lib/Base.m\nmethods\nfunction check(f)\nclose(f);\nend\nend\nend\n',
        'lib/private/other.m': 'function y = other()\ny = 2;\nend\n',
        'tests/matlab/testOther.m': 'function testOther()\n% Guards:\n% - lib/Base.m\ny = other();\nend\n',
        'tests/matlab/private/own.m': 'function y = own()\ny = 1;\nend\n',
        'tests/matlab/testOwn.m': 'function testOwn()\n% Guards:\n% - lib/Base.m\ny = own();\nend\n',
    }
    root = _project(tmp_path, files)
    (root / 'pyproject.toml').write_text(TABLE + table, encoding='utf-8')
    _git(root, 'add', '-A')
    _git(root, 'commit', '-qm', 'MATLAB subclass')
    status, rows, text, err = _run(root)
    assert status == 0, err
    assert rows['tests/matlab/testChild.m']['private_reach'] == 1, (rows, text)
    assert rows['tests/matlab/testPrivate.m']['private_reach'] is None
    assert rows['tests/matlab/testShadow.m']['private_reach'] is None
    assert 'partial:tests/matlab/testPrivate.m' in text
    assert 'partial:tests/matlab/testShadow.m' in text
    _assert_partial(root, rows, text, 'tests/matlab/testPrivate.m')
    assert rows['tests/matlab/testDeep.m']['private_reach'] == 1
    assert rows['tests/matlab/testBareClose.m']['private_reach'] == 0
    assert rows['tests/matlab/testOther.m']['private_reach'] == 0
    assert rows['tests/matlab/testOwn.m']['private_reach'] == 0


@pytest.mark.parametrize("language", sorted(_LANGUAGES))
def test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot(tmp_path, language):
    plugin, setup, setup_text, code, code_text, test, test_text, counted = _LANGUAGES[language]
    table = (f'\n[tool.test_graph.plugins.{plugin}]\ntests = "tests/{plugin}"\nsetup = "{setup}"\n'
             f'canaries = ["{test}"]\n')
    files = {setup: setup_text, code: code_text, test: test_text}
    if language == "javascript":
        guard = "// Guards:\n// - lib/mod.py\n"
        side, chosen, decoy = "lib/side.js", "lib/choice.js", "lib/choice/index.js"
        files[side] = "// Promises:\n// - Version one.\ninitialize();\n"
        for owner in (chosen, decoy):
            files[owner] = "// Promises:\n// - Version one.\nexport function shown() { return 1; }\n"
        partial, external = "tests/javascript/partial.test.js", "tests/javascript/external.test.js"
        files[partial] = (guard + 'import "../../lib/side.js";\nconst choice = require("../../lib/choice");\n'
                          'choice.shown();\nrequire("./" + computed);\n')
        files[external] = guard + 'const fs = require("fs");\n'
    if language == "r":
        guard = "# Guards:\n# - lib/mod.py\n"
        checkout, relative = "lib/shared.R", "tests/r/lib/shared.R"
        for owner in (checkout, relative):
            files[owner] = "# Promises:\n# - Version one.\nshown <- function() 1\n"
        partial = "tests/r/test-partial.R"
        files[partial] = guard + 'source(file = "lib/shared.R")\nsource(paste0("shared", ext))\nshown()\n'
    if language == "rust":
        files["Cargo.toml"] = '[package]\nname = "fixture"\n[lib]\npath = "lib/lib.rs"\n'
        files[test] += "use fixture::unknown;\n"
    if language == "fortran":
        files["lib/other.f90"] = "module other\ncontains\nsubroutine other_call()\nend subroutine other_call\nend module other\n"
        files["tests/fortran/test_local.f90"] = ("! Guards:\n! - lib/lib.f90\nsubmodule (lib) test_local\ncontains\n"
            "subroutine exercise()\ninteger :: other_call\nother_call = 1\nend subroutine exercise\nend submodule test_local\n")
        files["tests/fortran/test_use_shadow.f90"] = ("! Guards:\n! - lib/lib.f90\nsubmodule (lib) test_use_shadow\ncontains\n"
            "subroutine exercise()\nuse other\ncall other_call()\nend subroutine exercise\nend submodule test_use_shadow\n")
        files["lib/bridge.f90"] = "module bridge\nuse lib, only: renamed => shown\nprivate\npublic :: renamed\nend module bridge\n"
        files["tests/fortran/test_external.f90"] = ("! Guards:\n! - lib/lib.f90\nprogram external\n"
            "use lib, only: alias => &\n & shown, value\ncall alias()\nprint *, value\nend program external\n")
        files["tests/fortran/test_bridge.f90"] = ("! Guards:\n! - lib/lib.f90\nprogram test_bridge\n"
            "use bridge, only: final => renamed\ncall final()\nend program test_bridge\n")
        files["tests/fortran/test_unknown.f90"] = "! Guards:\n! - lib/lib.f90\nprogram test_unknown\nuse missing_module\nend program test_unknown\n"
        choice = "module choice\ncontains\nsubroutine available()\nend subroutine available\nend module choice\n"
        for path in ("lib/choice_a.f90", "lib/choice_b.f90", "tests/fortran/test_choice_decoy.f90"):
            files[path] = choice
        files["tests/fortran/test_choices.f90"] = ("! Guards:\n! - lib/lib.f90\nprogram test_choices\n"
            "use choice, only: alias => available\ncall alias()\nend program test_choices\n")
        files["lib/mixed.f90"] = ("module hidden_side\nprivate\ncontains\nsubroutine shared_name()\n"
            "end subroutine shared_name\nend module hidden_side\nmodule public_side\ncontains\n"
            "subroutine shared_name()\nend subroutine shared_name\nend module public_side\n")
        files["tests/fortran/test_public_side.f90"] = ("! Guards:\n! - lib/lib.f90\nprogram test_public_side\n"
            "use public_side, only: shown => shared_name\ncall shown()\nend program test_public_side\n")
    if language == "java":
        files["lib/other/Foreign.java"] = "package other;\nclass Hidden { }\n"
        files["tests/java/OtherTest.java"] = "// Guards:\n// - lib/Lib.java\npackage elsewhere;\nclass OtherTest { int Hidden; }\n"
        files["tests/java/ExprTest.java"] = "// Guards:\n// - lib/Lib.java\nclass ExprTest { void test() { Hidden.call(); Lib.call(); } }\n"
        files["tests/java/ShadowTest.java"] = "// Guards:\n// - lib/Lib.java\nclass ShadowTest { void test() { Object Hidden = null; Hidden.toString(); } }\n"
        for package in ("pkg", "alternate", "samepkg"):
            files[f"lib/{package}/Visible.java"] = (f"// Promises:\n// - Version one.\npackage {package};\n"
                                                     "public class Visible { public static void make() {} }\n")
        guard = "// Guards:\n// - lib/mod.py\n"
        files["tests/java/ImportTest.java"] = (guard + "package samepkg;\nimport pkg.Visible;\nimport alternate.*;\n"
                                              "class ImportTest { Visible value; }\n")
        files["tests/java/WildcardTest.java"] = (guard + "package elsewhere;\nimport pkg.*;\nimport alternate.*;\n"
                                                "class WildcardTest { Visible value; }\n")
        files["tests/java/QualifiedTest.java"] = (guard + "package elsewhere;\nimport alternate.*;\n"
                                                 "class QualifiedTest { Object value = new pkg.Visible(); }\n")
        files["tests/java/StaticTest.java"] = (guard + "package elsewhere;\nimport static pkg.Visible.make;\n"
                                              "class StaticTest { void call() { make(); } }\n")
        files["tests/java/ReceiverTest.java"] = (guard + "package elsewhere;\n"
                                                "class ReceiverTest { static class Holder { Member Visible; }\n"
                                                "static class Member { void make() {} }\n"
                                                "void call(Holder pkg) { pkg.Visible.make(); } }\n")
        outer = "lib/pkg/Outer.java"
        files[outer] = ("// Promises:\n// - Keep the nested type.\npackage pkg;\n"
                        "public class Outer { public static class Inner {} }\n")
        nested = set()
        for name, scope, spelling in (
                ("SameNestedTest", "package pkg;\n", "Outer.Inner"),
                ("WildcardNestedTest", "package elsewhere;\nimport pkg.*;\n", "Outer.Inner"),
                ("QualifiedNestedTest", "package elsewhere;\n", "pkg.Outer.Inner")):
            path = f"tests/java/{name}.java"
            files[path] = guard + scope + f"class {name} {{ {spelling} value; }}\n"
            nested.add(path)
    if language == "julia":
        files["tests/julia/test_import.jl"] = '# Guards:\n# - lib/lib.jl\ninclude("../../lib/lib.jl")\nusing .Lib: hidden\nhidden()\n'
        files["lib/with_include.jl"] = ('module Other\nexport shown2\ninclude("parts.jl")\nend\n'
                                       'module Unsettled\nwhich = "parts.jl"\ninclude(which)\nend\n')
        files["lib/parts.jl"] = 'include("child.jl")\n'
        files["lib/child.jl"] = 'shown2() = 1\nhidden2() = 2\n'
        files["tests/julia/test_nested.jl"] = '# Guards:\n# - lib/with_include.jl\ninclude("../../lib/with_include.jl")\nusing .Other\nOther.shown2(); Other.hidden2()\n'
        files["Project.toml"] = 'name = "CairnProbe"\nuuid = "a26c9844-859a-4d18-b591-a68285e0166e"\nversion = "0.1.0"\n'
        files["src/CairnProbe.jl"] = 'module CairnProbe\nexport shown3\nshown3() = 1\nhidden3() = 2\nend\n'
        files["lib/Decoy.jl"] = 'module CairnProbe\nunrelated() = 2\nend\n'
        files["tests/julia/test_project.jl"] = '# Guards:\n# - lib/lib.jl\nusing CairnProbe\nCairnProbe.shown3(); CairnProbe.hidden3()\n'
        files["tests/julia/test_dynamic.jl"] = ('# Guards:\n# - lib/lib.jl\ninclude("../../lib/lib.jl")\n'
                                               'which = joinpath(@__DIR__, "computed.jl")\ninclude(which)\n'
                                               'using .Lib\n@assert Lib.hidden() == 2\n')
        for name in ('a', 'b'):
            files[f'lib/{name}.jl'] = '# Promises:\n# - Choice has a value.\nmodule Choice\nvalue() = 1\nend\n'
        files["tests/julia/test_choices.jl"] = ('# Guards:\n# - lib/lib.jl\ninclude("../../lib/a.jl")\n'
                                               'include("../../lib/b.jl")\nusing .Choice\nChoice.value()\n')
        files["tests/julia/test_include_peer.jl"] = '# Guards:\n# - lib/lib.jl\ninclude("test_lib.jl")\n'
        imported_owner = "lib/import_owner.jl"
        files[imported_owner] = '# Promises:\n# - Return one.\nmodule ViaBridge\nshown() = 1\nend\n'
        files["lib/import_bridge.jl"] = ('module BridgeSibling\nwhich = "elsewhere.jl"\ninclude(which)\nend\n'
                                         'include("import_owner.jl")\n')
        files["tests/julia/test_import_bridge.jl"] = ('# Guards:\n# - lib/lib.jl\n'
                                                     'include("../../lib/import_bridge.jl")\n'
                                                     'using .ViaBridge\nViaBridge.shown()\n')
    if language in ("c", "cpp"):
        header_test = test.replace("test_lib", "test_header")
        header = "lib/lib.h" if language == "c" else "lib/lib.hpp"
        include = f'"../../{header}"' if language == "c" else '<lib.hpp>\n#include <vector>'
        files[code] = code_text.replace("- x", "- Version one.")
        files[header] = "int shown(void);\n"
        files[header_test] = (test_text.replace(f"// - {code}", "// - lib/mod.py")
                              .replace(f'"../../lib/lib.{language}"', include)
                              .replace("int main", "static int hidden(void) { return 3; }\nint main"))
        guard = "// Guards:\n// - lib/mod.py\n"
        helper = f"lib/helper.{language}"
        local = f"tests/{language}/test_local_lookup.{language}"
        partial = f"tests/{language}/other/test_partial.{language}"
        files[helper] = code_text.replace("- x", "- Version one.")
        files[f"tests/{language}/helper.{language}"] = code_text
        direct = f'#include "helper.{language}"\n'
        files[local] = guard + direct + "int main(void) { return shown(); }\n"
        files[partial] = guard + direct + "#include COMPUTED_HEADER\nint main(void) { return shown(); }\n"
        earlier, later = f"tests/{language}/shadow.h", "lib/shadow.h"
        shadow = f"tests/{language}/test_shadow.{language}"
        files[earlier] = "lib.h"
        files[later] = "int other(void);\n"
        files[shadow] = guard + '#include "shadow.h"\nint main(void) { return 0; }\n'
    root = _project(tmp_path, files)
    base = TABLE.replace('root_files = []', 'root_files = ["setup.jl"]').replace(
        '{path = "lib", kind = "code"}', '{path = "lib", kind = "code"}, {path = "src", kind = "code"}') if language == "julia" else TABLE
    (root / "pyproject.toml").write_text(base + table, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "plugin")
    status, rows, text, err = _run(root)
    assert status == 0, err
    row = rows[test]
    assert row["language"] == language and row["missing_promises"] is False
    _assert_refusals(root, test, code)
    if counted:
        assert row["private_reach"] == (0 if language == 'matlab' else 1)
        if language == "javascript":
            assert rows[external]["private_reach"] == 0
            _assert_partial(root, rows, text, partial, (side, chosen), settled=(external,))
            config = select.load_config(root)
            tree, _ = select.read_worktree(root, config)
            assert partial not in _select_promise_edit(tree, config, decoy)
        if language == "r":
            _assert_partial(root, rows, text, partial, (checkout,))
            config = select.load_config(root)
            tree, _ = select.read_worktree(root, config)
            index = select.build_index(tree, config, infer=False, snapshot=tree)
            assert {target for _, target, _ in index["tests"][partial]["allImports"]} == {checkout, relative}
        if language == "julia":
            nested, package, dynamic, choices, peer, bridged = (f"tests/julia/test_{name}.jl" for name in (
                "nested", "project", "dynamic", "choices", "include_peer", "import_bridge"))
            assert rows["tests/julia/test_import.jl"]["private_reach"] == 1
            assert rows[nested]["private_reach"] == rows[package]["private_reach"] == 1
            for path in (dynamic, choices):
                assert rows[path]["private_reach"] is None
                assert f"partial:{path}" in text
            config = select.load_config(root)
            tree, ids = select.read_worktree(root, config)
            index = select.build_index(tree, config, infer=False, snapshot=tree)
            assert index["readerPartial"] == {dynamic, choices}
            links = {path: set(index["tests"][path]["allImports"]) for path in (dynamic, package, choices, bridged)}
            assert ("Lib", "lib/lib.jl", "Lib") in links[dynamic]
            assert links[package] == {("CairnProbe", "src/CairnProbe.jl", "CairnProbe")}
            assert {link for link in links[choices] if link[2] == "Choice"} == {
                ("Choice", "lib/a.jl", "Choice"), ("Choice", "lib/b.jl", "Choice")}
            assert ("ViaBridge", imported_owner, "ViaBridge") in links[bridged]
            keys = select.result_keys(tree, ids, config)
            for path in (nested, package, dynamic, choices, bridged):
                assert not select.key_mismatch(keys[path], keys[path])
            for source in ("lib/a.jl", "lib/b.jl"):
                edited = {**tree, source: tree[source].replace(b"has a value", b"has one value")}
                assert choices in select.select_tests(tree, edited, config)["selected"]

            owner = root / imported_owner
            owner.write_text(files[imported_owner].replace("Return one.", "Return a single value."), encoding="utf-8")
            changed_tree, changed_ids = select.read_worktree(root, config)
            assert bridged in select.select_tests(tree, changed_tree, config)["selected"]
            updated_keys = select.result_keys(changed_tree, changed_ids, config)
            assert select.key_mismatch(keys[bridged], updated_keys[bridged])
            owner.write_bytes(b"\xff")
            for missing in (False, True):
                if missing:
                    owner.unlink()
                changed_tree, changed_ids = select.read_worktree(root, config)
                updated_keys = select.result_keys(changed_tree, changed_ids, config)
                assert f"plugin:file:{imported_owner}" in select.key_mismatch(updated_keys[bridged], updated_keys[bridged])
                assert not select.key_mismatch(updated_keys[package], updated_keys[package])
            owner.write_bytes(tree[imported_owner])

            child = root / "lib/child.jl"
            child.write_text('public hidden2\nshown2() = 1\nhidden2() = 2\n', encoding="utf-8")
            assert _run(root)[1][nested]["private_reach"] == 0
            coverage_out, coverage_err = io.StringIO(), io.StringIO()
            assert cli.main(["coverage", "--current"], coverage_out, coverage_err, root) == 0, coverage_err.getvalue()
            assert "lib/with_include.jl:Other.hidden2" in coverage_out.getvalue()
            out, err = io.StringIO(), io.StringIO()
            assert cli.main(["select", "HEAD"], out, err, root) == 0, err.getvalue()
            assert nested in out.getvalue()
            child.unlink()
            changed_tree, changed_ids = select.read_worktree(root, config)
            keys = select.result_keys(changed_tree, changed_ids, config)
            assert "plugin:file:lib/child.jl" in select.key_mismatch(keys[nested], keys[nested])
            assert not select.key_mismatch(keys[package], keys[package])
            child.write_text(files["lib/child.jl"], encoding="utf-8")

            (root / test).write_bytes(b"\xff")
            changed_tree, changed_ids = select.read_worktree(root, config)
            keys = select.result_keys(changed_tree, changed_ids, config)
            assert all(select.key_mismatch(keys[path], keys[path]) for path in (test, peer))
            assert not select.key_mismatch(keys[nested], keys[nested])
            (root / test).write_text(files[test], encoding="utf-8")

            manifest = root / "Project.toml"
            manifest.write_text('name = "Other"\n', encoding="utf-8")
            status, changed, changed_text, _ = _run(root)
            assert status == 0 and changed[package]["private_reach"] is None
            assert f"partial:{package}" in changed_text
            changed_tree, changed_ids = select.read_worktree(root, config)
            key = select.result_keys(changed_tree, changed_ids, config)[package]
            assert "plugin:file:Project.toml" in key and not select.key_mismatch(key, key)
            out, err = io.StringIO(), io.StringIO()
            assert cli.main(["select", "HEAD"], out, err, root) == 0, err.getvalue()
            assert package in out.getvalue()
            manifest.write_text('[package\n', encoding="utf-8")
            assert f"unavailable:{package}" in _run(root)[2]
            changed_tree, changed_ids = select.read_worktree(root, config)
            key = select.result_keys(changed_tree, changed_ids, config)[package]
            assert "plugin:file:Project.toml" in select.key_mismatch(key, key)
        if language == "fortran":
            local, use_shadow, external, bridge, unknown, choices, public_side = (
                f"tests/fortran/test_{name}.f90" for name in (
                    "local", "use_shadow", "external", "bridge", "unknown", "choices", "public_side"))
            assert rows[use_shadow]["private_reach"] == rows[external]["private_reach"] == rows[bridge]["private_reach"] == 0
            for path in (local, unknown, choices, public_side):
                assert rows[path]["private_reach"] is None, rows[path]
                assert f"partial:{path}" in text
            config = select.load_config(root)
            tree, ids = select.read_worktree(root, config)
            index = select.build_index(tree, config, infer=False, snapshot=tree)
            links = {path: set(index["tests"][path]["allImports"]) for path in (local, use_shadow, bridge, choices, public_side)}
            assert ("other_call", "lib/lib.f90", "other_call") not in links[local]
            assert links[use_shadow] == {("other_call", "lib/other.f90", "other_call")}
            assert ("final", "lib/lib.f90", "shown") in links[bridge]
            assert links[choices] == {("alias", "lib/choice_a.f90", "available"),
                                      ("alias", "lib/choice_b.f90", "available")}
            assert ("shown", "lib/mixed.f90", "shared_name") in links[public_side]
            keys = select.result_keys(tree, ids, config)
            for path in (local, unknown, choices, public_side):
                assert not select.key_mismatch(keys[path], keys[path])

            source = root / "lib/lib.f90"
            source.write_text(code_text.replace("integer, public :: value = 1", "integer, public :: value = 2"),
                              encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            assert cli.main(["select", "HEAD"], out, err, root) == 0, err.getvalue()
            assert bridge in out.getvalue()
            (root / "lib/bridge.f90").write_text(files["lib/bridge.f90"].replace("use lib", "use missing_module"),
                                               encoding="utf-8")
            _, changed, changed_text, _ = _run(root)
            assert changed[bridge]["private_reach"] is None
            assert f"partial:{bridge}" in changed_text

            for required in (setup, "lib/choice_a.f90"):
                input_path = root / required
                input_path.write_bytes(b"\xff")
                changed_tree, changed_ids = select.read_worktree(root, config)
                keys = select.result_keys(changed_tree, changed_ids, config)
                assert all(select.key_mismatch(keys[path], keys[path]) for path in (test, external, unknown))
                input_path.write_text(files[required], encoding="utf-8")
            (root / local).write_bytes(b"\xff")
            changed_tree, changed_ids = select.read_worktree(root, config)
            keys = select.result_keys(changed_tree, changed_ids, config)
            assert select.key_mismatch(keys[local], keys[local])
            assert not select.key_mismatch(keys[external], keys[external])
        if language == "java":
            assert rows["tests/java/OtherTest.java"]["private_reach"] == 0
            assert rows["tests/java/ExprTest.java"]["private_reach"] == 1
            imported, wildcard, qualified, static, receiver, shadow = (
                f"tests/java/{name}Test.java" for name in ("Import", "Wildcard", "Qualified", "Static", "Receiver", "Shadow"))
            assert rows[imported]["private_reach"] == rows[qualified]["private_reach"] == 0
            for path in (wildcard, static, shadow, *sorted(nested)):
                assert rows[path]["private_reach"] is None, rows[path]
                assert f"partial:{path}" in text
            config = select.load_config(root)
            tree, ids = select.read_worktree(root, config)
            keys = select.result_keys(tree, ids, config)
            for path in (wildcard, static, shadow, *sorted(nested)):
                assert not select.key_mismatch(keys[path], keys[path])
            watched = {imported, wildcard, qualified, static, receiver}
            for package, expected in (("pkg", {imported, wildcard, qualified, static}),
                                      ("alternate", {wildcard}), ("samepkg", set())):
                source = f"lib/{package}/Visible.java"
                after = {**tree, source: tree[source].replace(b"Version one", b"Version two")}
                assert set(select.select_tests(tree, after, config)["selected"]) & watched == expected

            (root / outer).write_text(files[outer].replace("Keep the nested type.", "Extend the nested type."),
                                      encoding="utf-8")
            updated, updated_ids = select.read_worktree(root, config)
            assert set(select.select_tests(tree, updated, config)["selected"]) & (watched | nested) == nested
            after_keys = select.result_keys(updated, updated_ids, config)
            assert all(select.key_mismatch(keys[path], after_keys[path]) for path in nested)
            (root / outer).write_bytes(tree[outer])

            source = root / "lib/alternate/Visible.java"
            source.write_bytes(b"\xff")
            refused, refused_ids = select.read_worktree(root, config)
            keys = select.result_keys(refused, refused_ids, config)
            assert all(select.key_mismatch(keys[path], keys[path]) for path in (wildcard, qualified))
            source.write_text(files["lib/alternate/Visible.java"], encoding="utf-8")
            (root / wildcard).write_bytes(b"\xff")
            refused, refused_ids = select.read_worktree(root, config)
            keys = select.result_keys(refused, refused_ids, config)
            assert select.key_mismatch(keys[wildcard], keys[wildcard])
            assert not select.key_mismatch(keys[qualified], keys[qualified])
        if language in ("c", "cpp"):
            assert rows[header_test]["private_reach"] == 0
            assert rows[local]["private_reach"] == rows[shadow]["private_reach"] == 0
            _assert_partial(root, rows, text, partial, (helper,), settled=(local,))
            config = select.load_config(root)
            tree, ids = select.read_worktree(root, config)
            assert header_test in _select_promise_edit(tree, config, code)
            keys = select.result_keys(tree, ids, config)
            (root / header).write_text("int shown(void);\n#define HEADER_VERSION 2\n", encoding="utf-8")
            changed, changed_ids = select.read_worktree(root, config)
            assert header_test in select.select_tests(tree, changed, config)["selected"]
            after = select.result_keys(changed, changed_ids, config)
            assert select.key_mismatch(keys[header_test], after[header_test])
            out, err = io.StringIO(), io.StringIO()
            assert cli.main(["lookup", header], out, err, root) == 0, err.getvalue()
            assert header_test not in out.getvalue()

            # Change the type in Git while keeping the blob ID on both revisions.
            head = select.verify_revision(root, "HEAD")
            before, before_ids = select.read_revision(root, head, config)
            _git(root, "update-index", "--cacheinfo", f"120000,{before_ids[earlier]},{earlier}")
            _git(root, "commit", "-qm", "Refuse the first header without changing its blob id")
            head = select.verify_revision(root, "HEAD")
            refused, refused_ids = select.read_revision(root, head, config)
            assert shadow in select.select_tests(before, refused, config)["selected"]
            rejected = select.result_keys(refused, refused_ids, config)
            assert select.key_mismatch(rejected[shadow], rejected[shadow])
            assert not select.key_mismatch(rejected[partial], rejected[partial])

            source = root / earlier
            source.unlink()
            try:
                make_symlink(source, root / later)
            except pytest.skip.Exception:
                # Keep the revision, replacement and removal checks when the host cannot create a link.
                pass
            else:
                assert f"unavailable:{shadow}" in _run(root)[2]
                live, live_ids = select.read_worktree(root, config)
                worktree_keys = select.result_keys(live, live_ids, config)
                assert select.key_mismatch(worktree_keys[shadow], worktree_keys[shadow])
                assert not select.key_mismatch(worktree_keys[partial], worktree_keys[partial])
                source.unlink()
            source.write_text(files[earlier], encoding="utf-8")
            regular, regular_ids = select.read_worktree(root, config)
            regular_key = select.result_keys(regular, regular_ids, config)[shadow]
            assert not select.key_mismatch(regular_key, regular_key)

            source.unlink()
            fallback, fallback_ids = select.read_worktree(root, config)
            fallback_key = select.result_keys(fallback, fallback_ids, config)[shadow]
            assert not select.key_mismatch(fallback_key, fallback_key)
            assert select.key_mismatch(regular_key, fallback_key)
            (root / later).write_text("int next(void);\n", encoding="utf-8")
            edited, _ = select.read_worktree(root, config)
            assert shadow in select.select_tests(fallback, edited, config)["selected"]
    else:
        assert row["private_reach"] is None
        _assert_partial(root, rows, text, test)
        assert f"{language}: 1 test file(s); private reach not checked" in text
