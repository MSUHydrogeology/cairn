"""The MATLAB reader gives the test graph the facts the Python reader gives, and the core selects over them.

Guards:
- dev.tools._test_graph.languages.matlab.reader.summarize
- dev/tools/_test_graph/core/scan.py::Reader.block_digests
- dev/tools/_test_graph/core/scan.py::Reader.definition_digests
- dev/tools/_test_graph/core/scan.py::Reader.file_digest
- dev/tools/_test_graph/core/scan.py::Reader.install
- dev/tools/_test_graph/core/scan.py::Reader.owner_hash
- dev/tools/_test_graph/core/scan.py::Reader.source_layout
- dev.tools._test_graph.core.paths.is_code_path
- dev.tools._test_graph.core.keys._stable_hash
- dev.tools._test_graph.core.index.build_index
- dev.tools._test_graph.core.paths.code_reader
- dev.tools._test_graph.core.guards.guards
- dev.tools._test_graph.core.keys.key_mismatch
- dev.tools._test_graph.core.keys.result_keys
- dev.tools._test_graph.core.select.select_tests
- dev.tools._test_graph.core.coverage._drift_rows
- dev.tools._test_graph.core.guards.index_guards
- dev.tools._test_graph.languages.fact_cache.reuse_source_analysis
- dev.tools._test_graph.languages.fact_cache.summarize
- dev.tools._source_analysis.languages.matlab._parsed
- dev.tools._source_analysis.languages.matlab._scan
- dev.tools._source_analysis.languages.matlab.complete_snapshot

Needs no MATLAB: every input is a synthetic tree, and nothing here runs a test.
"""

import hashlib

import pytest

from dev.tools._test_graph.core import coverage, select
from dev.tools._test_graph.core import config as graph_config, guards as graph_guards, index as graph_index, keys as graph_keys, paths
from dev.tools._test_graph.languages.matlab import reader

_CONFIG = """[tool.test_graph]
roots = [{path = "tests", kind = "tests"}, {path = "src", kind = "code"}]
root_files = []
broad_folders = []
program_folders = []
home_files = []
deps_skip_extras = []
deps_skip_packages = []
programs = []
reexport_module = ""
dispatch_file = ""
dispatch_prefix = ""
skip_marker = ""
skip_folder = ""

[tool.test_graph.plugins.matlab]
tests = "tests"
setup = "setup.m"
canaries = ["tests/testCanary.m"]

[tool.test_graph.plugins.python]
tests = "tests"
pytest_config = "pyproject.toml"
canaries = ["tests/test_canary.py"]
"""

SETUP = b"function setup\nend\n"
LIBRARY = b"""function r = lib(x)
% LIB help text.
% Promises:
% - Return the sum of the value and its helper.
r = helper(x) + feval('viaName');
end

function r = helper(x)
% Promises:
% - Add one.
r = x + 1;
end

function r = viaName(x)
% Promises:
% - Return three.
r = 3;
end

function r = alone(x)
% Promises:
% - Return two.
r = 2;
end
"""
CLASS = b"""classdef Box < handle
% Promises:
% - Hold a value.
properties
    Value = 1
end
methods
    function r = read(obj)
    % Promises:
    % - Read the value.
    r = obj.Value + obj.scale();
    end
    function r = write(obj)
    % Promises:
    % - Write the value.
    r = feval('rescale', obj);
    end
end
methods (Access = private)
    function r = scale(obj)
    % Promises:
    % - Scale up.
    r = 10;
    end
    function r = rescale(obj)
    % Promises:
    % - Scale down.
    r = 0.1;
    end
end
end
"""


def _test(*guards):
    lines = "".join(f"% - {entry}\n" for entry in guards)
    return ("function tests = testSample\n% Guards:\n" + lines
            + "tests = functiontests(localfunctions);\nend\nfunction testOne(testCase)\nend\n").encode()


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    root = tmp_path_factory.mktemp("matlab_graph")
    (root / ".git").mkdir()
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "pyproject.toml").write_text(_CONFIG, encoding="utf-8")
    (root / "setup.m").write_bytes(SETUP)
    (root / "tests/testCanary.m").write_bytes(_test())
    (root / "tests/test_canary.py").write_bytes(b"def test_canary():\n    pass\n")
    return graph_config.load_config(root)


def _ids(tree):
    return {path: hashlib.sha1(raw).hexdigest() for path, raw in tree.items()}


def _keys(tree, config):
    return graph_keys.result_keys(tree, _ids(tree), config)


def _selected(before, after, config):
    return select.select_tests(before, after, config)["selected"]


def _digest(text):
    return reader.file_digest("a.m", text.encode(), "blob")


# (name, one source, a variant that differs only inside a comment, a variant that differs in code)
_HARD_CASES = [
    ("percent in a char and a string", "x = 'a%b'; y = \"c%d\";  % one\n",
     "x = 'a%b'; y = \"c%d\";  % two\n", "x = 'a%b'; y = \"c%e\";  % one\n"),
    ("transpose after x, ), ] and a transpose", "a = x'; b = (x)'; c = [1 2]'; d = x'';  % one\n",
     "a = x'; b = (x)'; c = [1 2]'; d = x'';  % two\n", "a = x'; b = (x)'; c = [1 3]'; d = x'';  % one\n"),
    ("case with a percent in its string", "switch k\ncase 'a%b'\n  q = 1;\nend  % one\n",
     "switch k\ncase 'a%b'\n  q = 1;\nend  % two\n", "switch k\ncase 'a%c'\n  q = 1;\nend  % one\n"),
    ("string after a space inside brackets", "q = [a 'b%'];  % one\n", "q = [a 'b%'];  % two\n",
     "q = [a 'b%z'];  % one\n"),
    ("command syntax", "disp 'x%'  % one\n", "disp 'x%'  % two\n", "disp 'x%y'  % one\n"),
    ("block comment", "x = 1;\n%{\nif never\n%}\ny = 2;\n", "x = 1;\n%{\nif other\n%}\ny = 2;\n",
     "x = 1;\n%{\nif never\n%}\ny = 3;\n"),
    ("continuation comment", "m = 1 + ... one\n    2;\n", "m = 1 + ... two\n    2;\n", "m = 1 + ... one\n    3;\n"),
    ("shell line", "!echo 5%one\n", "!echo 5%one\n", "!echo 5%two\n"),
    ("dots in a double-quoted string", 'disp("a...b")\nz = 1;\n', 'disp("a...b")\nz = 1;\n',
     'disp("a...c")\nz = 1;\n'),
    ("end inside an index", "function f(x)\ny = x(end);  % one\nend\n", "function f(x)\ny = x(end);  % two\nend\n",
     "function f(x)\ny = x(end - 1);  % one\nend\n"),
]


@pytest.mark.parametrize("case", _HARD_CASES, ids=[case[0] for case in _HARD_CASES])
def test_the_scanner_keeps_code_and_drops_only_comments(case):
    _name, source, comment_edit, code_edit = case
    assert _digest(source) == _digest(comment_edit)
    assert _digest(source) != _digest(code_edit)
    assert not _digest(source).startswith("blob")


def test_blocks_are_counted_against_end_and_an_unbalanced_file_is_refused():
    facts = reader.summarize("src/Box.m", CLASS, {}, declarations=True)
    assert facts["kinds"] == {"Box": "class", "Box.read": "function", "Box.write": "function",
                              "Box.scale": "function", "Box.rescale": "function"}
    assert facts["public"] == {"Box", "Box.read", "Box.write"}
    flat = b"function a()\nif x\n  y = 1;\nend\nfunction b()\nz = 2;\n"
    assert set(reader.summarize("src/flat.m", flat, {})["kinds"]) == {"a", "b"}
    for broken in (b"function a()\nif x\n", b"function a()\nend\nend\n", b"x = [1 2;\n", b"%{\nnever closed\n"):
        assert reader.summarize("src/bad.m", broken, {}) is None
        assert reader.file_digest("src/bad.m", broken, "blob") == "blob"
        assert reader.definition_digests(broken, promises=False)[0]


def test_a_function_file_gives_one_public_entry_and_private_locals():
    facts = reader.summarize("src/lib.m", LIBRARY, {}, declarations=True)
    assert facts["public"] == {"lib"}
    assert facts["topDefs"] == {"lib", "helper", "viaName", "alone"}
    assert {"helper", "viaName"} <= facts["refs"]["lib"]
    assert "alone" not in facts["refs"]["lib"]
    assert set(facts["declarations"]) == {"lib#promises", "helper#promises", "viaName#promises", "alone#promises"}
    # A blank line after the list's entries ends the help block, so a body comment joins no promise.
    body = LIBRARY.replace(b"% - Add one.\n", b"% - Add one.\n\n% Check the input first.\n")
    assert reader.summarize("src/lib.m", body, {}, declarations=True)["declarations"]["helper#promises"] == ["- Add one."]


def test_a_test_file_reports_its_guards_and_the_lines_it_could_not_read():
    facts = reader.summarize("tests/testSample.m", _test("src/lib.m", "src/lib.m::alone"), {}, isTest=True)
    assert facts["fileGuards"] == {"src/lib.m", "src/lib.m::alone"}
    assert facts["promises"] == set() and not facts["guardIssues"]
    bad = reader.summarize("tests/testSample.m", _test("not a path"), {}, isTest=True)
    assert bad["guardIssues"]
    assert reader.summarize("src/lib.m", LIBRARY.replace(b"% LIB help text.", b"% Guards:\n% - bad entry"), {}) is None


def test_a_help_text_edit_changes_no_key_and_selects_nothing(config):
    before = {"src/lib.m": LIBRARY, "tests/testLib.m": _test("src/lib.m::lib"), "tests/testAll.m": _test("src/lib.m"),
              "setup.m": SETUP}
    after = {**before, "src/lib.m": LIBRARY.replace(b"% LIB help text.", b"% LIB help text, reworded.\n\n")}
    assert _keys(before, config) == _keys(after, config)
    assert _selected(before, after, config) == []


def test_a_promise_edit_and_a_guard_list_edit_select(config):
    before = {"src/lib.m": LIBRARY, "tests/testLib.m": _test("src/lib.m::lib"), "setup.m": SETUP}
    promise = {**before, "src/lib.m": LIBRARY.replace(b"- Add one.", b"- Add two.")}
    assert _selected(before, promise, config) == ["tests/testLib.m"]
    guards = {**before, "tests/testLib.m": _test("src/lib.m::lib", "src/lib.m::alone")}
    assert _selected(before, guards, config) == ["tests/testLib.m"]


def test_a_method_edit_selects_only_that_method_and_a_properties_edit_selects_the_file(config):
    before = {"src/Box.m": CLASS, "tests/testRead.m": _test("src/Box.m::read"),
              "tests/testWrite.m": _test("src/Box.m::Box.write"), "setup.m": SETUP}
    read = {**before, "src/Box.m": CLASS.replace(b"r = obj.Value + obj.scale();", b"r = obj.Value * obj.scale();")}
    assert _selected(before, read, config) == ["tests/testRead.m"]
    properties = {**before, "src/Box.m": CLASS.replace(b"Value = 1", b"Value = 2")}
    assert _selected(before, properties, config) == ["tests/testRead.m", "tests/testWrite.m"]
    keys = _keys(before, config)
    assert "body:src/Box.m::Box.read" in keys["tests/testRead.m"]
    assert "body:src/Box.m::Box.write" not in keys["tests/testRead.m"]


def test_a_private_edit_selects_the_guards_of_the_publics_that_reach_it(config):
    before = {"src/Box.m": CLASS, "tests/testRead.m": _test("src/Box.m::read"),
              "tests/testWrite.m": _test("src/Box.m::write"), "setup.m": SETUP}
    by_name = {**before, "src/Box.m": CLASS.replace(b"- Scale up.", b"- Scale up twice.")}
    assert _selected(before, by_name, config) == ["tests/testRead.m"]
    by_string = {**before, "src/Box.m": CLASS.replace(b"- Scale down.", b"- Scale down twice.")}
    assert _selected(before, by_string, config) == ["tests/testWrite.m"]


def test_an_unreached_local_selects_only_the_tests_that_name_it(config):
    before = {"src/lib.m": LIBRARY, "tests/testLib.m": _test("src/lib.m::lib"),
              "tests/testAlone.m": _test("src/lib.m::alone"), "setup.m": SETUP}
    after = {**before, "src/lib.m": LIBRARY.replace(b"r = 2;", b"r = 5;")}
    assert _selected(before, after, config) == ["tests/testAlone.m"]


def test_a_path_name_guard_resolves_and_a_missing_name_is_reported(config):
    tree = {"src/lib.m": LIBRARY, "tests/testHere.m": _test("src/lib.m::alone"),
            "tests/testGone.m": _test("src/lib.m::nothere"), "setup.m": SETUP}
    index = graph_index.build_index({path: raw for path, raw in tree.items() if paths.is_code_path(path, config)}, config)
    edges, _bound, _tokens, issues = graph_guards.index_guards(index, set(tree), graph_guards.owner_names(index))
    assert edges[("src/lib.m", "alone")] == {"tests/testHere.m"}
    assert ("unresolved-guard", "tests/testGone.m", "src/lib.m::nothere") in issues
    keys = _keys(tree, config)
    assert keys["tests/testGone.m"]["guard:src/lib.m::nothere"] == "unresolved"


def test_a_setup_file_edit_selects_every_matlab_test(config):
    before = {"src/lib.m": LIBRARY, "tests/testLib.m": _test("src/lib.m::lib"),
              "tests/testNone.m": _test(), "setup.m": SETUP}
    after = {**before, "setup.m": b"function setup\npath('x');\nend\n"}
    assert _selected(before, after, config) == ["tests/testLib.m", "tests/testNone.m"]
    assert _keys(before, config)["tests/testNone.m"]["plugin:file:setup.m"] != _keys(after, config)["tests/testNone.m"][
        "plugin:file:setup.m"]


def test_a_calls_edit_changes_its_promise_key(config):
    caller = b"function g\n% Calls:\n% - src/lib.m\n% Promises:\n% - Call lib.\nend\n"
    before = {"src/lib.m": LIBRARY, "src/g.m": caller, "tests/testG.m": _test("src/g.m"), "setup.m": SETUP}
    after = {**before, "src/lib.m": LIBRARY.replace(b"- Add one.", b"- Add two.")}
    assert _keys(before, config)["tests/testG.m"]["plugin:promise:src/lib.m"] != _keys(after, config)[
        "tests/testG.m"]["plugin:promise:src/lib.m"]
    assert _selected(before, after, config) == ["tests/testG.m"]


def test_the_drift_row_counts_a_test_that_reaches_a_promise_only_through_a_calls_list(config):
    caller = b"function g\n% Calls:\n% - src/lib.m\n% Promises:\n% - Call lib.\nend\n"
    tree = {"src/lib.m": LIBRARY, "src/g.m": caller, "tests/testG.m": _test("src/g.m"), "setup.m": SETUP}
    index = graph_index.build_index({path: raw for path, raw in tree.items() if paths.is_code_path(path, config)}, config)
    edges, _bound, _tokens, _issues = graph_guards.index_guards(index, set(tree), graph_guards.owner_names(index))
    calls = {}
    for source, callees in graph_guards.plugin_calls(tree, config)[0].items():
        for callee in callees:
            calls.setdefault(callee, set()).add(source)
    assert coverage._drift_rows(index, {}, edges, calls)[0] == "promise-caller-reach\t1"


def _entry(name):
    return f"function value = {name}(varargin)\n% Promises:\n% - Return one.\nvalue = 1;\nend\n".encode()


def _base(name, parent=""):
    return (f"classdef {name}{parent}\nmethods (TestMethodSetup)\nfunction prepare(obj)\n"
            "% Promises:\n% - Return one.\nvalue = 1;\nend\nend\nend\n").encode()


@pytest.mark.parametrize("name, source, targets, ignored", [
    ("testSize", b"size(ones(2));\n", (), ("src/period.py",)),
    ("testContains", b"contains('abc', 'a');\n", (), ("src/lib.m",)),
    ("testDup", b"dup();\n", ("src/a/dup.m", "src/b/dup.m"), ()),
    ("testClose", b"close(f);\n", ("src/Thing.m",), ()),
    ("testFeval", b"feval('later');\n", ("src/later.m",), ()),
    ("testHandle", b"h = @later;\n", ("src/later.m",), ()),
    ("testCellfun", b"cellfun(@later, {1});\n", ("src/later.m",), ()),
    ("testEval", b"value = eval('later');\n", ("src/later.m",), ()),
    ("testDynamic", b"v = s.(f)(2);\nx = strcat('uns', 'een()');\neval(x);\nlater();\n",
     ("src/later.m",), ("src/unseen.m",)),
    ("testBare", b"classdef testBare < Base\nend\n", ("src/Base.m",), ()),
    ("testPkg", b"classdef testPkg < lhmtest.TestCase\nend\n", ("tests/+lhmtest/TestCase.m",), ()),
    ("testCycle", b"classdef testCycle < A\nend\n", ("src/A.m", "src/B.m"), ()),
    ("testOpaqueGuard", _test("src/broken.m"), (), ()),
])
def test_matlab_links_callable_owners_and_keeps_comparable_partial_results(config, name, source, targets, ignored):
    test = f"tests/{name}.m"
    before = {
        "setup.m": SETUP,
        test: source,
        "src/period.py": b'class PeriodPlan:\n    def size(self):\n        """Promises:\n        - Return one.\n        """\n        return 1\n',
        "src/lib.m": b"function lib()\nend\n" + _entry("contains"),
        "src/a/dup.m": _entry("dup"),
        "src/b/dup.m": _entry("dup"),
        "src/Thing.m": b"classdef Thing\nmethods\nfunction close(obj)\n% Promises:\n% - Return one.\nend\nend\nend\n",
        "src/later.m": _entry("later"),
        "src/unseen.m": _entry("unseen"),
        "src/Base.m": _base("Base"),
        "tests/+lhmtest/TestCase.m": _base("TestCase"),
        "src/A.m": _base("A", " < B"),
        "src/B.m": _base("B", " < A"),
        "src/broken.m": b"function broken()\nif true\n",
    }
    key = _keys(before, config)[test]
    assert bool(graph_keys.key_mismatch(key, key)) == (name == "testOpaqueGuard")
    for owner in (*targets, *ignored):
        if owner.startswith("tests/"):
            # A change to a tests-root support file's method body reruns its subclasses.
            changed = before[owner].replace(b"value = 1;", b"value = 2;")
        else:
            changed = before[owner].replace(b"Return one.", b"Return a value.")
        assert changed != before[owner]
        after = {**before, owner: changed}
        assert _selected(before, after, config) == ([test] if owner in targets else [])
        if name == "testEval":
            assert graph_keys.key_mismatch(key, _keys(after, config)[test])


def test_a_matlab_file_is_data_when_the_plugin_is_off(config):
    off = {**config, "plugins": {}}
    assert paths.code_reader("src/lib.m", off) is None
    assert not paths.is_code_path("src/lib.m", off)
    assert paths.code_reader("src/lib.m", config) is reader
    assert graph_keys._stable_hash("src/lib.m", LIBRARY, "blob", off) == "blob"


def test_guards_memo_isolates_sets_and_resets_when_added_changes(config):
    tree = {
        "src/lib.py": b"def helper():\n    return 1\n",
        "tests/test_lib.py": b"from src.lib import helper\n\ndef test_helper():\n    assert helper() == 1\n",
    }
    index = graph_index.build_index({path: raw for path, raw in tree.items() if paths.is_code_path(path, config)}, config)
    no_promises = graph_guards.guards(index, "src/lib.py", "helper", promises=False)
    assert no_promises == {"tests/test_lib.py"}
    no_promises.add("sentinel-mutated")
    assert graph_guards.guards(index, "src/lib.py", "helper", promises=False) == {"tests/test_lib.py"}
    assert graph_guards.guards(index, "src/lib.py", "helper", promises=True) == {"tests/test_lib.py"}
    assert ("src/lib.py", "helper", False) in index["guardMemo"]
    assert ("src/lib.py", "helper", True) in index["guardMemo"]
    added_tree = {
        **tree,
        "tests/test_added.py": b"from src.lib import helper\n\ndef test_added():\n    assert helper() == 1\n",
    }
    assert _selected(tree, added_tree, config) == ["tests/test_added.py"]
    assert "tests/test_added.py" in _keys(added_tree, config)


def test_languages_summarize_memo_keys_and_command_lifetime():
    from dev.tools._test_graph import languages

    calls = []

    class _StubReader:
        __name__ = "stub_reader"

        @staticmethod
        def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
            calls.append((path, raw, tuple(sorted(needles)), bool(declarations), bool(isTest)))
            return {"count": len(calls), "needles": frozenset(needles)}

    cfg_a = {"plugins": {"matlab": {"k": 1}}, "runtimeHint": "a"}
    cfg_b = {"plugins": {"matlab": {"k": 1}}, "runtimeHint": "b"}
    cfg_c = {"plugins": {"matlab": {"k": 2}}, "runtimeHint": "a"}

    assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"])["count"] == 1
    assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"])["count"] == 2

    with languages.reuse_source_analysis():
        first = languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"])
        assert first["count"] == 3
        assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_b, {"n1"}) is first
        assert len(calls) == 3
        assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_c, ["n1"])["count"] == 4
        assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"], declarations=True)["count"] == 5
        assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"], isTest=True)["count"] == 6

    assert languages.summarize(_StubReader, "src/a.m", b"raw", cfg_a, ["n1"])["count"] == 7
