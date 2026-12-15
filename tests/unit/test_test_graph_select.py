"""Graph selection, input reading and coverage on small trees.

Guards:
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.initialize.init_table
- dev.tools._test_graph.languages.python.initialize.init_defaults
- dev.tools._test_graph.core.config.load_config
- dev.tools._test_graph.core.trees.read_worktree
- dev.tools._test_graph.core.select.select_tests
- dev.tools._test_graph.core.keys.result_keys
- dev.tools._test_graph.core.keys.key_mismatch
- dev.tools._test_graph.core.status.board_report
- dev.tools._test_graph.core.store.persisted_facts
- dev.tools._test_graph.languages.summarize
- dev.tools._test_graph.core.scan.Reader.source_layout
- dev.tools._test_graph.core.scan.Reader.line_groups
- dev.tools._test_graph.core.environment.environment_fingerprint
- dev.tools._test_graph.core.coverage.report
- dev.tools._test_graph.core.coverage._drift_rows
- dev.tools._test_graph.languages.markdown.reader.data_value
- dev.tools._source_analysis.languages.markdown.read_document
- dev.tools._test_graph.core.scan.Reader.definition_digests
- dev.tools._test_graph.core.trees.build_trees
- dev.tools._test_graph.core.index.resolve_member
- dev.tools._test_graph.core.index.test_import_entities
- dev.tools._test_graph.core.guards.users
- dev.tools._test_graph.core.index.resolve_guard_globs
- dev.tools._source_analysis.resolver.direct_users
- dev.tools._source_analysis.resolver.resolve_member
- dev.tools._source_analysis.resolver.resolve_references
- dev.tools._source_analysis.languages.python.summarize_tree
- dev.tools._test_graph.languages.FactCache
- dev.tools._test_graph.languages.attach_fact_cache
- dev.tools._test_graph.languages.interpreter_version
- dev.tools._test_graph.languages.definition_digests
- dev.tools._test_graph.languages.block_digests
- dev.tools._test_graph.languages.file_digest
- dev.tools._test_graph.languages.guard_declaration
- dev.tools._test_graph.languages.test_hash
- dev.tools._test_graph.languages.owner_hash
- dev.tools._test_graph.core.run._print_preview
- dev.tools._test_graph.core.run._scope_refusal
- dev.tools._test_graph.languages.reader_for
- dev.tools._source_analysis.reader_for
- dev.tools._source_analysis.reuse_source_analysis
- dev.tools._test_graph.languages.reuse_source_analysis
- dev.tools._test_graph.core.scan.Reader.summarize
- tests/**/*.py
- dev.tools._test_graph.core.config.plugin_inputs
- dev.tools._test_graph.languages.python.runner.project_inputs
- dev.tools._test_graph.languages.matlab.runner.project_inputs
- dev.tools._test_graph.core.config.config_text
- dev.tools._test_graph.core.config.config_path
- dev.tools._test_graph.core.config.moved_key
- dev.tools._test_graph.core.config.exact_entry
- dev.tools._test_graph.core.config.read_pyproject
- dev.tools._test_graph.core.config.read_pyproject_bytes
- dev.tools._test_graph.core.guards.member
- dev.tools._test_graph.core.guards.owner_names
- dev.tools._test_graph.core.guards.resolve
- dev.tools._test_graph.core.guards.index_guards
- dev.tools._test_graph.core.guards.explicit
- dev.tools._test_graph.core.guards.import_reach
- dev.tools._test_graph.core.guards.module_guards
- dev.tools._test_graph.core.guards.deleted_guards
- dev.tools._test_graph.core.guards.definition_guards
- dev.tools._test_graph.core.guards.opaque_guards
- dev.tools._test_graph.core.guards.tests_below
- dev.tools._test_graph.core.guards.setup_closure
- dev.tools._test_graph.core.guards.spread_guards
- dev.tools._test_graph.core.guards.unit_guards
- dev.tools._test_graph.core.guards.data_guards
- dev.tools._test_graph.core.guards.declared_guards
- dev.tools._test_graph.core.guards.export_guards
- dev.tools._test_graph.core.guards.declared_path_guards
- dev.tools._test_graph.core.guards.plugin_calls
- dev.tools._test_graph.core.guards.plugin_test_guards
- dev.tools._test_graph.core.index.dotted_name
- dev.tools._test_graph.core.index.summarize
- dev.tools._test_graph.core.index.needle
- dev.tools._test_graph.core.index.bindings
- dev.tools._test_graph.core.index.under_tests
- dev.tools._test_graph.core.index.unlinked
- dev.tools._test_graph.core.keys.nests_outside_functions
- dev.tools._test_graph.core.paths.kind
- dev.tools._test_graph.core.paths.prebuilt_suffixes
- dev.tools._test_graph.core.paths.is_prebuilt
- dev.tools._test_graph.core.paths.document_reader
- dev.tools._test_graph.core.paths.is_prose
- dev.tools._test_graph.core.paths.is_code_path
- dev.tools._test_graph.core.paths.is_declared_source
- dev.tools._test_graph.core.paths.is_declaration_document
- dev.tools._test_graph.core.paths.refused_source
- dev.tools._test_graph.core.paths.is_declared_markdown
- dev.tools._test_graph.core.paths.source_plugin
- dev.tools._test_graph.core.paths.is_folder_setup
- dev.tools._test_graph.core.paths.is_data
- dev.tools._test_graph.core.select.changed_definitions
- dev.tools._test_graph.core.select.print_selection
- dev.tools._test_graph.core.trees.data_value
- dev.tools._test_graph.core.trees.untag_tracked
- dev.tools._test_graph.core.trees.regular_prose

Whole-file guard reasons:
tests/**/*.py — document
"""

import ast
import hashlib
import json
import io
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from dev.tools._test_graph import languages
from dev.tools._test_graph.core import cli, paths, select, store
from dev.tools._test_graph.core import config as graph_config, environment, initialize, keys as graph_keys, status as graph_status, trees
from tests._graph_fixture import _commit_fixture, _git
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
CANARY = "tests/unit/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"


def _set_routine_limit(root, limit):
    """Write the table's routine run-file limit (the graph table, not a test helper, now holds it)."""
    path = root / "pyproject.toml"
    text = re.sub(r"^routine_run_file_threshold = .*\n", "", path.read_text(encoding="utf-8"), flags=re.M)
    path.write_text(text.replace("broad_folders = []", f"broad_folders = []\nroutine_run_file_threshold = {limit}", 1),
                    encoding="utf-8")


@pytest.fixture
def config():
    return graph_config.load_config(ROOT / "dev/tools")


def _write(root, path, data):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


@pytest.fixture
def project(tmp_path):
    table = (ROOT / "pyproject.toml").read_text(encoding="utf-8").partition("\n[tool.test_graph_roster]")[0]
    (tmp_path / "pyproject.toml").write_text(table, encoding="utf-8")
    settings = tomllib.loads(table)["tool"]["test_graph"]
    for row in settings["roots"]:
        (tmp_path / row["path"]).mkdir()
    (tmp_path / "dev/tools").mkdir()
    for name in settings["root_files"]:
        _write(tmp_path, name, b"")
    _write(tmp_path, "dev/component.py", b"def result():\n    return 1\n")
    for path in (TARGET, NEIGHBOR, CANARY):
        _write(tmp_path, path, _guarded("dev/component.py"))
    _git(tmp_path, "init", "-q")
    _commit_fixture(tmp_path, ".")
    return tmp_path


def _command(root, *args, status=0):
    out, err = io.StringIO(), io.StringIO()
    assert cli.main(args, out=out, err=err, start=root / "dev/tools") == status, out.getvalue() + err.getvalue()
    return out.getvalue(), err.getvalue()


def _init_project(root):
    (root / "src/sample").mkdir(parents=True)
    _write(root, "src/sample/__init__.py", b"def value():\n    return 1\n")
    _write(root, TARGET, b"def test_value():\n    pass\n")
    (root / "pyproject.toml").write_text('[project]\nname = "sample"\n', encoding="utf-8")
    _git(root, "init", "-q")


def _guarded(*names, body="def test_it():\n    pass\n", imports=""):
    head = '"""Check.\n\nGuards:\n' + "".join(f"- {name}\n" for name in names) + '"""\n' if names else '"""Check."""\n'
    return (head + imports + body).encode()


def _promised(name, text, body="return 1"):
    return (f'def {name}():\n    """Return it.\n\n    Promises:\n    - {text}\n    """\n    {body}\n').encode()


@pytest.mark.parametrize("case", ["existing-table", "linked-pyproject", "no-tests", "bad-pythonpath", "overlapping-scopes"])
def test_init_and_the_table_refuse_unsafe_or_incomplete_setups(tmp_path, case):
    root = tmp_path
    _init_project(root)
    before = (root / "pyproject.toml").read_bytes()
    if case == "existing-table":
        before += b'\n[tool.test_graph]\nroots = []\n'
        (root / "pyproject.toml").write_bytes(before)
    elif case == "linked-pyproject":
        (root / "real.toml").write_bytes(before)
        (root / "pyproject.toml").unlink()
        try:
            make_symlink(root / "pyproject.toml", root / "real.toml")
        except OSError:
            pytest.skip("this host cannot make a symbolic link")
    elif case == "no-tests":
        shutil.rmtree(root / "tests")
    if case == "overlapping-scopes":
        initialize.init_table(root)
        text = (root / "pyproject.toml").read_text(encoding="utf-8")
        (root / "pyproject.toml").write_text(
            text + '\n[tool.test_graph.plugins.other]\ntests = "tests"\nsetup = "setup.py"\ncanaries = ["tests/test_target.py"]\n',
            encoding="utf-8")
        with pytest.raises(ValueError, match="plugins"):
            graph_config.load_config(root)
        return
    if case == "bad-pythonpath":
        initialize.init_table(root)
        text = (root / "pyproject.toml").read_text(encoding="utf-8")
        (root / "pyproject.toml").write_text(text.replace('pythonpath = ["src"]', 'pythonpath = ["../src"]'),
                                             encoding="utf-8")
        with pytest.raises(ValueError, match="pythonpath"):
            graph_config.load_config(root)
        return
    with pytest.raises(ValueError):
        initialize.init_table(root)
    assert (root / "pyproject.toml").read_bytes() == before


@pytest.mark.parametrize("case, refusal", [
    ("one-in-ini", ""), ("one-in-pyproject", ""), ("ini-without-testpaths-wins", "tests-kept"),
    ("two-in-ini-string", "exactly one folder"), ("two-in-pyproject-list", "exactly one folder"),
    ("nested", "one plain top-level folder"), ("glob", "one plain top-level folder"),
    ("missing", "one plain top-level folder"), ("empty-folder", "no Python test file in tests/"),
])
def test_init_reads_the_one_testpaths_folder_and_refuses_others(tmp_path, case, refusal):
    root = tmp_path
    _init_project(root)
    pyproject = (root / "pyproject.toml")
    if case == "one-in-ini":
        (root / "tests").rename(root / "check")
        (root / "pytest.ini").write_text("[pytest]\ntestpaths = check\n", encoding="utf-8")
    elif case == "one-in-pyproject":
        (root / "tests").rename(root / "check")
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["check"]\n', encoding="utf-8")
    elif case == "ini-without-testpaths-wins":  # pytest reads pytest.ini alone: pyproject's testpaths is not seen
        (root / "pytest.ini").write_text("[pytest]\naddopts = -q\n", encoding="utf-8")
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["check"]\n', encoding="utf-8")
    elif case == "two-in-ini-string":
        (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests other\n", encoding="utf-8")
    elif case == "two-in-pyproject-list":
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["tests", "other"]\n', encoding="utf-8")
    elif case in ("nested", "glob", "missing"):
        (root / "tests/inner").mkdir()
        (root / "tests/inner/test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
        entry = {"nested": "tests/inner", "glob": "te*", "missing": "absent"}[case]
        (root / "pytest.ini").write_text(f"[pytest]\ntestpaths = {entry}\n", encoding="utf-8")
    else:
        shutil.rmtree(root / "tests")
        (root / "tests/__pycache__").mkdir(parents=True)
        (root / "tests/__pycache__/test_cached.py").write_text("", encoding="utf-8")
    before = pyproject.read_bytes()
    if refusal == "tests-kept":
        initialize.init_table(root)
        assert '{path = "tests", kind = "tests"}' in pyproject.read_text(encoding="utf-8")
        return
    if refusal:
        with pytest.raises(ValueError, match=refusal):
            initialize.init_table(root)
        assert pyproject.read_bytes() == before and not (root / "tests/canary").exists()
        return
    initialize.init_table(root)
    table = pyproject.read_text(encoding="utf-8")
    assert '{path = "check", kind = "tests"}' in table and '{path = "tests"' not in table
    assert (root / "check/canary/test_canary.py").is_file() and not (root / "tests").exists()


def test_coverage_inspection_separates_guards_from_imports_without_a_store(project):
    candidate = project / NEIGHBOR
    candidate.write_text(
        "from dev.component import result\nfrom dev.imported import api\n\n"
        "from dev.facade import exposed\n\n"
        "def test_value():\n    assert result() == api() == exposed() == 1\n",
        encoding="utf-8",
    )
    (project / "dev/imported.py").write_text("def api():\n    return 1\n", encoding="utf-8")
    (project / "dev/facade.py").write_text(
        "from dev.imported import api as exposed\n__all__ = ['exposed']\n", encoding="utf-8")
    (project / "docs/maintained.md").write_text(
        "<!-- promises: first -->\n<!-- promises: second -->\n", encoding="utf-8")
    (project / "docs/plans").mkdir()
    (project / "docs/plans/record.md").write_text("A deliberation record.\n", encoding="utf-8")
    (project / "docs/unknown.ipynb").write_text('{"cells": [], "metadata": {}, "nbformat": 4}\n',
                                                    encoding="utf-8")
    component = project / "dev/component.py"
    component.write_text(
        'def result():\n    """Promises:\n    - Return the fixture value.\n    """\n    return 1\n',
        encoding="utf-8",
    )
    listing = dict(line.split("\t") for line in _command(project, "lookup", "dev/component.py")[0].splitlines())
    assert "guard" in listing[TARGET].split(",")
    assert "import" in listing[NEIGHBOR].split(",")
    assert "guard" not in listing[NEIGHBOR].split(",")
    inventory = project / "dev/inventory.py"
    inventory.write_text(
        '"""Promises:\n- Shared inventory contract.\n"""\n'
        'def first():\n    return 1\n\n'
        'def second():\n    return 2\n\n'
        'def _helper():\n    return 3\n\n'
        'class Api:\n'
        '    def __init__(self):\n'
        '        """Promises:\n        - Construct an API instance.\n        """\n'
        '    def _private(self):\n'
        '        """Promises:\n        - Return the private fixture value.\n        """\n'
        'class _Hidden:\n'
        '    def member(self):\n'
        '        """Promises:\n        - Return the hidden member value.\n        """\n'
        '        return 3\n', encoding="utf-8")
    broad = project / "tests/test_broad_guard.py"
    broad.write_text(
        '"""Broad guard fixture.\n\nGuards:\n- dev/tools/**\n"""\n'
        'def test_broad_guard():\n    pass\n', encoding="utf-8")
    (project / TARGET).write_text(
        '"""Explicit guard fixture.\n\nGuards:\n- dev.component.result\n"""\n'
        'from dev.component import result\n\ndef test_result():\n    assert result() == 1\n',
        encoding="utf-8")
    # Its glob guard reaches ``result`` only through this caller.
    _write(project, "dev/tools/_test_graph/core/select.py",
           b"from dev.component import result\n\n\ndef load_config():\n    return result()\n")
    _commit_fixture(project, "dev", "docs", "tests")
    report, issues = _command(project, "coverage", "--current", status=2)
    assert "shared-contract-review\tdev/inventory.py:first" in report
    assert "shared-contract-review\tdev/inventory.py:second" in report
    assert "missing-symbol-promise\tdev/inventory.py:_Hidden.member" not in report
    assert "private-symbol-promise\tdev/inventory.py:Api._private" in report
    assert "private-symbol-promise\tdev/inventory.py:_Hidden.member" in report
    assert "private-symbol-promise\tdev/inventory.py:Api.__init__" not in report
    assert "missing-symbol-promise\tdev/inventory.py:Api.__init__" not in report
    assert "dev/inventory.py:_helper" not in report
    assert "missing-file-promise\tdocs/maintained.md" in report
    assert "unclassified-input\tdocs/unknown.ipynb\tnotebook behavior" in report
    assert "docs/plans/record.md" not in report
    assert "dev/facade.py:exposed" not in report
    assert "guard-coverage\tdev/inventory.py:Api.__init__\tno-guard" in report
    assert "guard-coverage\tdev/inventory.py:Api._private\tno-guard" in report
    assert "guard-coverage\tdev/component.py:result\tbroader-file-guard" in report
    assert "guard-coverage\tdev/imported.py:api\timport-only" in report
    assert "incomplete\tdocs/maintained.md" in issues
    assert "guard-coverage\tdev/tools/_test_graph/core/select.py:load_config\tbroader-glob-guard" in report
    assert "promise-caller-reach\t1\n" in report
    # A function key counts only the guards that name it, not its file's.
    assert "most-guarded\tdev/component.py\t1\n" in report and "most-guarded\tdev/component.py:result\t1\n" in report
    assert not (project / ".git/test-graph").exists()


def test_coverage_compares_two_commits_across_a_committed_rename(project):
    _git(project, "mv", NEIGHBOR, "tests/test_renamed_neighbor.py")
    _commit_fixture(project, "tests")
    out, _ = _command(project, "coverage", "HEAD~1", "HEAD")
    assert "tests/test_renamed_neighbor.py" in out


def test_coverage_between_commits_lists_the_changes_own_missing_promises(project):
    block = '    """Promises:\n    - Return one.\n    """\n'

    def compare():
        out, err = io.StringIO(), io.StringIO()
        status = cli.main(("coverage", "HEAD~1", "HEAD"), out=out, err=err, start=project / "dev/tools")
        return out.getvalue(), err.getvalue(), status

    old = "dev/old_owner.py"
    _write(project, old, f"def kept():\n{block}    return 1\n\ndef _was_private():\n    return 2\n".encode())
    _write(project, "dev/untouched.py", b"def left_alone():\n    return 1\n")
    _commit_fixture(project, "dev")
    _write(project, old, f"def kept():\n{block}    return 1\n\ndef was_private():\n    return 2\n".encode())
    _write(project, "dev/added.py", f"def fresh():\n    return 1\n\ndef documented():\n{block}    return 1\n".encode())
    _write(project, "dev/bare.py", b"VALUE = 1\n")
    _commit_fixture(project, "dev")
    out, err, status = compare()
    assert {line for line in err.splitlines() if line.startswith("missing-")} == {
        "missing-symbol-promise\tdev/added.py:fresh", "missing-symbol-promise\tdev/old_owner.py:was_private",
        "missing-file-promise\tdev/bare.py"}
    assert "missing-" not in out
    # The rows change no exit status: the one new row is the unguarded promise on ``documented``.
    assert status == 1 and "new\tuncovered\tdev/added.py:documented" in err
    # A moved function counts as new where it lands; a block there clears it.
    _git(project, "mv", "dev/added.py", "dev/moved.py")
    _commit_fixture(project, "dev")
    err = compare()[1]
    assert {line for line in err.splitlines() if line.startswith("missing-")} == {
        "missing-symbol-promise\tdev/moved.py:fresh"}
    _write(project, "dev/moved.py", f"def fresh():\n{block}    return 1\n".encode())
    _commit_fixture(project, "dev")
    assert "missing-" not in compare()[1]


def test_lost_public_promise_and_changed_test_helper_select_their_readers(config):
    facade = "dev/fixture_api.py"
    helper = "tests/fixture_inputs.py"
    before = {
        "dev/fixture_owner.py": (
            b'def answer():\n'
            b'    """Promises:\n    - Return the fixture value.\n    """\n    return 1\n'
        ),
        facade: b'from dev.fixture_owner import answer as public\n__all__ = ["public"]\n',
        helper: b'def expected():\n    return 1\n',
        TARGET: b'"""Guards:\n- dev.fixture_api.public\n"""\nfrom dev.fixture_api import public\ndef test_public():\n    assert public() == 1\n',
        NEIGHBOR: b'from tests.fixture_inputs import expected\ndef test_input():\n    assert expected() == 1\n',
    }
    lost = {**before, facade: b'__all__ = []\n'}
    assert set(select.select_tests(before, lost, config)["selected"]) == {TARGET}
    edited = {**before, helper: b'def expected():\n    return 2\n'}
    assert set(select.select_tests(before, edited, config)["selected"]) == {NEIGHBOR}

    guarded = {**before, TARGET: b'"""Guards:\n- dev/fixture_owner.py\n"""\n'
               b'def test_owner():\n    pass\n',
               NEIGHBOR: b'"""Guards:\n- dev/fixture_api.py\n"""\n'
               b'def test_caller_path():\n    pass\n'}
    unreadable = {**guarded, "dev/fixture_owner.py": b'\0unreadable'}
    assert set(select.select_tests(unreadable, guarded, config)["selected"]) == {TARGET, NEIGHBOR}


def test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint(project):
    pyproject = project / 'pyproject.toml'
    base = pyproject.read_text(encoding='utf-8')

    def measured():
        config = graph_config.load_config(project / 'dev/tools')
        return config['hash'], config['settingsHash'], environment.environment_fingerprint(project, config=config)

    plain = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_one"]\n', encoding='utf-8')
    with_table = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_two"]\n', encoding='utf-8')
    assert measured() == with_table == plain


def test_an_environment_yml_comment_or_blank_line_edit_leaves_the_deps_hash_unchanged(project):
    env = project / 'environment.yml'
    env.write_text('# note\ndependencies:\n  - numpy\n', encoding='utf-8')
    config = graph_config.load_config(project / 'dev/tools')

    def deps():
        return environment.environment_fingerprint(project, config=config)['deps']

    base = deps()
    env.write_text('# reworded note\n\ndependencies:\n  # another\n  - numpy\n', encoding='utf-8')
    assert deps() == base
    env.write_text('# note\ndependencies:\n  - numpy\n  - scipy\n', encoding='utf-8')
    assert deps() != base


def test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes(config):
    data = "docs/source.md"
    product = "dev/component.py"
    caller = "dev/caller.py"
    before = {
        data: b"previous",
        product: b'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n',
        caller: b"from dev.component import result\n\ndef read():\n    return result()\n",
        TARGET: b'"""Guards:\n- docs/source.md\n"""\n\ndef test_target():\n    pass\n',
        NEIGHBOR: b'"""Guards:\n- dev.caller.read\n"""\n\ndef test_neighbor():\n    pass\n',
    }
    header = before[TARGET]
    formatted = {**before, TARGET: header.replace(b"docs/source.md", b"`docs/source.md`")}
    assert select.select_tests(before, formatted, config)["selected"] == []

    edited = {**before, TARGET: header.replace(b"docs/source.md", b"dev.component.result")}
    verdict = select.select_tests(before, edited, config)
    assert verdict["selected"] == verdict["guard_only"] == [TARGET]
    verdict = select.select_tests(before, {**edited, data: b"new"}, config)
    assert verdict["selected"] == [TARGET] and verdict["guard_only"] == []

    changed = {**edited, product: before[product].replace(b"Return one.", b"Return an integer.")}
    assert select.select_tests(edited, changed, config)["selected"] == [NEIGHBOR, TARGET]


def test_a_body_edit_of_an_unguarded_promised_owner_is_named_unguarded(config):
    product = "dev/component.py"
    source = b'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n'
    before = {product: source}
    verdict = select.select_tests(before, {product: source.replace(b"return 1", b"return 2")}, config)
    assert verdict["selected"] == [] and verdict["unguarded"] == [(product, "result")]

    guard = "tests/test_whole.py"
    guarded = {product: source, guard: b'"""Guards:\n- dev/component.py\n"""\n\ndef test_x():\n    pass\n'}
    edited = {**guarded, product: source.replace(b"return 1", b"return 2")}
    assert select.select_tests(guarded, edited, config)["unguarded"] == []
    reworded = {**guarded, product: source.replace(b"Return one.", b"Return 1.")}
    assert select.select_tests(guarded, reworded, config)["unguarded"] == []


def test_a_glob_guard_selects_matching_top_level_and_nested_files(project):
    guarded = "tests/test_pkg_folder.py"
    other = "tests/test_other_folder.py"
    member = {"dev/pkg/a.py": (b"VALUE = 1\n", b"VALUE = 2\n"),
              "dev/pkg/nested/b.py": (b"VALUE = 1\n", b"VALUE = 2\n")}
    unrelated = "dev/pkg/notes.md"
    for path, (original, _) in member.items():
        _write(project, path, original)
    _write(project, unrelated, b"Notes.\n")
    _write(project, "dev/other/a.py", b"VALUE = 1\n")
    _write(project, guarded, _guarded("dev/pkg/**/*.py"))
    _write(project, other, _guarded("dev/other/**"))
    _commit_fixture(project, "dev", "tests")
    cfg = graph_config.load_config(project / "dev/tools")
    before, _ = trees.read_worktree(project, cfg)
    for path, (original, edited) in member.items():
        _write(project, path, edited)
        after, _ = trees.read_worktree(project, cfg)
        assert select.select_tests(before, after, cfg)["selected"] == [guarded]
        _write(project, path, original)
    _write(project, unrelated, b"More notes.\n")
    after, _ = trees.read_worktree(project, cfg)
    assert select.select_tests(before, after, cfg)["selected"] == []
    listing = dict(line.split("\t") for line in _command(project, "lookup", "dev/pkg/a.py")[0].splitlines())
    assert "guard" in listing[guarded].split(",")
    assert other not in listing


def test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list(config):
    module = "dev/hubmod.py"

    def hub(promise, result="1"):
        return (f'"""Hub.\n\nPromises:\n- {promise}\n"""\n\n\n'
                f'def work():\n    return {result}\n').encode()

    def test_file(guards):
        head = f'"""Guards:\n{guards}\n"""\n\n' if guards else ""
        return (head + "import dev.hubmod as hubmod  # noqa: F401\n\n\ndef test_it():\n    pass\n").encode()

    tests = {
        "tests/test_none.py": None,
        "tests/test_names.py": "- dev/hubmod.py",
        "tests/test_module.py": "- dev.hubmod",
        "tests/test_other.py": "- dev.other.thing",
        "tests/test_folder.py": "- dev/**",
        "tests/test_dotted.py": "- dev.hubmod.work",
        "tests/test_unparsed.py": "- dev.other.thing\n- this line is not an entry!",
    }
    before = {module: hub("Return one."), "dev/other.py": b"def thing():\n    return 1\n"}
    before.update({path: test_file(guards) for path, guards in tests.items()})

    promised = {**before, module: hub("Return an integer.")}
    verdict = select.select_tests(before, promised, config)
    assert sorted(verdict["selected"]) == [
        "tests/test_folder.py", "tests/test_module.py", "tests/test_names.py", "tests/test_none.py"]

    body = {**before, module: hub("Return one.", result="2")}
    verdict = select.select_tests(before, body, config)
    assert sorted(verdict["selected"]) == ["tests/test_dotted.py", "tests/test_folder.py", "tests/test_names.py"]


# Files that a test guards whole and that carry no promises yet. The Maintainer's rule is that a file
# guarded whole states its promises: on its functions and classes, or in a top-of-file block when it has
# none (as ``coverage`` asks). The list starts as the block-less Python and Markdown rows of the
# guard table (promise-blocks plan 1, appendix), plus two files guarded whole since it was measured. It
# only shrinks: plan 2 removes an entry in the same commit that adds the file's block or drops its last
# whole guard, and deletes this constant when it is empty.
_WHOLE_GUARDS_AWAITING_BLOCKS = frozenset({
    "dev/plans/_template.md",
    "dev/proposals/_template.md",
    "tests/check_cairn.py",
})


def _tracked_files(root):
    """Return the paths Git tracks under ``root``, or None where Git cannot say."""
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return {name for name in listed.stdout.decode("utf-8", "surrogateescape").split("\0") if name}


def _has_module_block(raw):
    """Say whether a Python file's module docstring has a ``Promises:`` section with words in it."""
    from dev.tools._test_graph.core import facts
    from dev.tools._test_graph.languages.python import reader as python_reader

    opaque, digests = python_reader.definition_digests(raw, promises=True)
    if facts.MODULE_PROMISE_UNIT not in digests:
        return False
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError):
        return False
    texts = python_reader._promise_texts(tree, []).get(facts.MODULE_PROMISE_UNIT, [])
    return any(character.isalnum() for text in texts for character in text)


def _lacks_python_promises(name, raw, config):
    """Say whether a Python file lacks the promises ``coverage`` asks of it.

    A file with no functions or classes needs a top-of-file block. A file with them needs a block on each
    public function, class and public method of a class, as ``coverage``'s ``missing-symbol-promise`` reads
    them; there too a top-of-file block still covers them (``shared-contract-review``) until the cleanup pass
    that moves those blocks onto the functions.
    """
    from dev.tools._test_graph.core import facts
    from dev.tools._test_graph.languages.python import reader as python_reader

    summary = python_reader.summarize(name, raw, config, declarations=True)
    if summary is None:
        return True
    if _has_module_block(raw):
        return False
    if not summary["kinds"]:
        return True
    declared = {unit.removesuffix(facts.PROMISE_SUFFIX) for unit, phrases in summary["declarations"].items()
                if unit != facts.MODULE_PROMISE_UNIT and phrases and all(phrases)}
    for definition, kind in summary["kinds"].items():
        parents = definition.split(".")[:-1]
        if len(parents) > 1 or (parents and summary["kinds"].get(parents[0]) != "class"):
            continue
        if not parents and kind not in ("function", "class"):
            continue
        public = definition in summary["public"] or ("." not in definition and definition in summary["exports"])
        if public and definition not in declared:
            return True
    return False


def _whole_guards_without_blocks(root, config, tracked=None):
    """Return the Python and Markdown files named by literal whole-file guards that lack their promises.

    Reads the ``Guards:`` lists with the graph's parser, the Python promises with ``_lacks_python_promises``
    and the Markdown block with its document reader. A block with no words in it is no block. With
    ``tracked``, only tracked test files and tracked guarded files count, so a local untracked file
    cannot change the answer.
    """
    from dev.tools._test_graph.languages.markdown import reader as markdown_reader
    from dev.tools._test_graph.languages.python import reader as python_reader

    guarded = set()
    for path in sorted((root / config["testsPrefix"].rstrip("/")).rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if tracked is not None and relative not in tracked:
            continue
        if not paths.is_test_file(relative, config):
            continue
        try:
            tree = ast.parse(path.read_bytes())
        except (SyntaxError, ValueError):
            continue
        guarded |= python_reader._test_guards(tree, config)[1]
    lacking = set()
    for name in guarded:
        path = root / name
        if not path.is_file() or not name.lower().endswith((".py", ".md")):
            continue
        if tracked is not None and name not in tracked:
            continue
        raw = path.read_bytes()
        if name.endswith(".py"):
            has_block = not _lacks_python_promises(name, raw, config)
        else:
            try:
                has_block = markdown_reader.read_document(raw, notebook=False) is not None
            except ValueError:
                has_block = False
        if not has_block:
            lacking.add(name)
    return lacking


def test_a_whole_file_guard_names_a_file_with_a_promise_block(tmp_path, config):
    # Negative control on a scratch tree: a guarded file with a block gives no finding, one without is named.
    scratch = tmp_path / "scratch"
    (scratch / "tests").mkdir(parents=True)
    (scratch / "dev").mkdir()
    (scratch / "docs").mkdir()
    (scratch / "dev/blocked.py").write_text(
        '"""A module.\n\nPromises:\n- It answers.\n"""\n', encoding="utf-8")
    (scratch / "dev/bare.py").write_text('"""A module."""\n', encoding="utf-8")
    (scratch / "dev/empty.py").write_text('"""A module.\n\nPromises:\n"""\n', encoding="utf-8")
    (scratch / "dev/functions.py").write_text(
        '"""A module."""\n\n\ndef answer():\n    """Answer.\n\n    Promises:\n    - It answers.\n    """\n',
        encoding="utf-8")
    (scratch / "dev/unpromised.py").write_text('"""A module."""\n\n\ndef answer():\n    return 1\n', encoding="utf-8")
    (scratch / "docs/blocked.md").write_text("<!-- promises: it answers -->\n# Page\n", encoding="utf-8")
    (scratch / "docs/bare.md").write_text("# Page\n", encoding="utf-8")
    (scratch / "tests/test_scratch.py").write_text(
        '"""A test.\n\nGuards:\n- dev/blocked.py\n- dev/bare.py\n- dev/empty.py\n- dev/functions.py\n'
        '- dev/unpromised.py\n- docs/blocked.md\n- docs/bare.md\n"""\n',
        encoding="utf-8")
    assert _whole_guards_without_blocks(scratch, config) == {
        "dev/bare.py", "dev/empty.py", "dev/unpromised.py", "docs/bare.md"}
    # With a tracked list, an untracked guarded file and an untracked test file do not count.
    assert _whole_guards_without_blocks(
        scratch, config, tracked={"tests/test_scratch.py", "dev/blocked.py", "dev/bare.py"}) == {"dev/bare.py"}
    assert _whole_guards_without_blocks(scratch, config, tracked={"dev/bare.py"}) == set()

    # The real tree: no unlisted file is guarded whole without a block, and no listed file is stale.
    lacking = _whole_guards_without_blocks(ROOT, config, tracked=_tracked_files(ROOT))
    unlisted = sorted(lacking - _WHOLE_GUARDS_AWAITING_BLOCKS)
    assert not unlisted, f"guarded whole with no promise block; add the block: {unlisted}"
    stale = sorted(_WHOLE_GUARDS_AWAITING_BLOCKS - lacking)
    assert not stale, f"listed, but now has a block, is not guarded whole, or is gone; remove the entry: {stale}"


def test_planning_folders_are_not_read_by_the_graph(project):
    planning = ("dev/plans/note.md", "dev/proposals/note.md", "dev/strategy/note.md", "dev/PLANNING.md")
    control = "dev/tools/note.py"
    for path in (*planning, control):
        _write(project, path, b"# a change\n")
    _commit_fixture(project, "dev")
    cfg = graph_config.load_config(project / "dev/tools")
    with_exclusions, _ = trees.read_worktree(project, cfg)
    without_exclusions, _ = trees.read_worktree(project, dict(cfg, unread=(), unreadFiles=frozenset()))
    assert control in with_exclusions
    assert set(planning).isdisjoint(with_exclusions)
    assert set(planning) <= without_exclusions.keys()


def _key_files():
    """The fixture tree every parity case edits: product code, callers, helpers, setup and data."""
    return {
        "dev/component.py": (
            b'"""Component.\n\nPromises:\n- The module returns integers.\n"""\n\n'
            + _promised("result", "Return one.") + b"\n\n"
            + b"def _private():\n    return result() + 1\n\n\n"
            + _promised("public", "Return two.", "return _private()")),
        "dev/caller.py": b"from dev.component import result\n\n\ndef read():\n    return result()\n",
        "dev/outer.py": b"from dev.caller import read\n\n\ndef outer():\n    return read()\n",
        "dev/loader.py": (
            b"import importlib.util\n\n\ndef load():\n"
            b"    spec = importlib.util.spec_from_file_location(\"component\", \"component.py\")\n"
            b"    module = importlib.util.module_from_spec(spec)\n    spec.loader.exec_module(module)\n"
            b"    return module.result()\n"),
        "dev/other.py": b"def plain():\n    return 3\n",
        "dev/model.py": (
            b"class Model:\n    def solve(self, x):\n        \"\"\"Solve.\n\n        Promises:\n        - Halve the value.\n"
            b"        \"\"\"\n        return x / 2\n\n    def execute(self, x):\n        return self.solve(x)\n"),
        "dev/whole.py": b'"""Whole.\n\nPromises:\n- It answers.\n"""\n\n\ndef whole():\n    return 4\n',
        "dev/second.py": _promised("result", "Return one."),
        "dev/third.py": _promised("result", "Return three."),
        "dev/middle.py": b"from dev.component import result\n",
        "dev/facade.py": b"from dev.middle import result\n\n__all__ = ['result']\n",
        "dev/data.json": b"{}\n",
        "dev/text.json": b"{}\n",
        "docs/page.txt": b"page\n",
        "docs/guide.md": b"# Guide\n",
        "README.md": b"# Readme\n",
        "templates/docs/guide.md": b"<!-- promises: It guides. -->\n# Guide\n",
        "templates/orphan.md": b"<!-- promises: Nobody guards it. -->\n",
        "templates/mod.py": b'"""Mod.\n\nPromises:\n- It answers.\n"""\n',
        "tests/test_target.py": _guarded(
            "dev.component.result", imports="from dev.component import result\n\n\n",
            body="def test_target():\n    assert result() == 1\n"),
        "tests/test_caller.py": _guarded("dev.caller.read"),
        "tests/test_outer.py": _guarded("dev.outer.outer"),
        "tests/test_loader.py": _guarded("dev/loader.py"),
        "tests/test_plain.py": _guarded("dev.other.plain"),
        "tests/test_execute.py": _guarded("dev/model.py::Model.execute"),
        "tests/test_importer.py": _guarded(imports="from dev.other import plain\n\n\n", body="def test_importer():\n    assert plain() == 3\n"),
        "tests/test_whole.py": _guarded("dev/whole.py"),
        "tests/test_facade.py": _guarded(
            "dev.facade.result", imports="from dev.facade import result\n\n\n",
            body="def test_facade():\n    assert result() == 1\n"),
        "tests/test_data.py": _guarded("dev/data.json"),
        "tests/test_text.py": _guarded(body="NAME = 'dev/text.json'\n\n\ndef test_text():\n    pass\n"),
        "tests/test_listed.py": _guarded(
            imports="from pathlib import Path\n\n\n",
            body="def test_listed():\n    assert list(Path('docs').glob('*.txt')) == []\n"),
        "tests/test_root.py": _guarded("README.md"),
        "tests/test_prose.py": _guarded("docs/guide.md"),
        "tests/test_prose_text.py": _guarded(body="NAME = 'docs/guide.md'\n\n\ndef test_prose_text():\n    pass\n"),
        "tests/test_declared.py": _guarded("templates/docs/guide.md"),
        "tests/test_templates_dir.py": _guarded("templates/docs/**"),
        "tests/test_mod.py": _guarded("templates/mod.py"),
        "tests/test_support.py": _guarded(
            imports="from tests.support import build, Maker\n\n\n",
            body="def test_support():\n    assert build() == 1 and Maker().run() == 2\n"),
        "tests/test_maker.py": _guarded(
            imports="from tests.support import Maker\n\n\n", body="def test_maker():\n    assert Maker().run() == 2\n"),
        "tests/test_mention.py": _guarded(body="build = 1\n\n\ndef test_mention():\n    assert build\n"),
        "tests/support.py": (
            b"def build():\n    return 1\n\n\nclass Maker:\n    def run(self):\n        return self._step()\n\n"
            b"    def _step(self):\n        return 2\n"),
        "tests/unit/conftest.py": (
            b'import pytest\n\nLIMIT = 3\n\n\n@pytest.fixture\ndef box():\n    return LIMIT\n\n\n'
            b'def make_limit():\n    """Make one.\n\n    Promises:\n    - It makes a limit.\n    """\n    return 4\n\n\n'
            b'def pytest_configure(config):\n    pass\n'),
        "tests/unit/test_box.py": _guarded(body="def test_box(box):\n    assert box == 3\n"),
        "tests/unit/test_boxed.py": _guarded("tests.unit.conftest.make_limit"),
        "tests/unit/test_below.py": _guarded(),
        "tests/unit/plug.py": b"VALUE = 1\n",
    }


def _key_inputs(config, files):
    """Build ``(tree, ids)`` as ``read_revision`` would, hashing every file as Git does."""
    tree, ids = {}, {}
    for path, raw in files.items():
        kind = None
        if isinstance(raw, tuple):
            raw, kind = raw
        blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw, usedforsecurity=False).hexdigest()
        if paths.is_code_path(path, config):
            tree[path] = trees._declared_input(path, raw, blob) if paths.is_declared_source(path, config) else raw
            ids[path] = blob
            continue
        value = trees.data_value(path, blob, None).decode("ascii")
        if kind == "md-other":
            value = "md-other:" + blob
        ids[path] = value
        tree[path] = (trees._declared_input(path, raw, blob) if paths.is_declared_markdown(path, config)
                      else value.encode("ascii"))
    return tree, ids


def _sub(path, old, new):
    def edit(files):
        text = files[path].decode()
        assert old in text, (path, old)
        files[path] = text.replace(old, new, 1).encode()
    return edit


def _put(path, raw):
    def edit(files):
        files[path] = raw
    return edit


def _remove(path):
    def edit(files):
        del files[path]
    return edit


# Case id: (entry kind it exercises, edits, extra tests whose key changes though select picks nothing for them
# (a difference of the plan, D1 to D9) or "rest" for every other test, whether select picks a file, config change).
_KEY_CASES = {
    "promise-edit": ("promise", [_sub("dev/component.py", "- Return one.", "- Return an integer.")], set(), True, None),
    "promise-added": ("promise", [_sub("dev/other.py", "def plain():\n", 'def plain():\n    """Plain.\n\n    Promises:\n    - Return three.\n    """\n')], set(), True, None),
    "promise-lost": ("promise", [_sub("dev/component.py", "\n\n    Promises:\n    - Return one.", "")], set(), True, None),
    "module-block": ("promise", [_sub("dev/whole.py", "- It answers.", "- It responds.")], set(), True, None),
    "test-edit": ("test", [_sub("tests/test_target.py", "== 1", "== 2")], set(), True, None),
    "test-comment": ("test", [_sub("tests/test_target.py", "def test_target", "# a comment\ndef test_target")], set(), False, None),  # a comment-only edit changes no key (v0.9.1)
    "guard-edit": ("guards", [_sub("tests/test_plain.py", "dev.other.plain", "other.plain")], set(), True, None),
    "new-test": ("absent", [_put("tests/test_new.py", _guarded())], set(), True, None),
    "conftest-fixture": ("support", [_sub("tests/unit/conftest.py", "return LIMIT", "return LIMIT + 0")], {"tests/unit/test_box.py"}, False, None),
    "conftest-hook": ("support", [_sub("tests/unit/conftest.py", "(config):\n    pass", "(config):\n    return None")], {"tests/unit/test_box.py", "tests/unit/test_boxed.py", "tests/unit/test_below.py"}, False, None),
    "conftest-promise": ("support", [_sub("tests/unit/conftest.py", "- It makes a limit.", "- It makes a number.")], set(), True, None),
    "plugin-registration": ("support", [_sub("tests/unit/conftest.py", "LIMIT = 3", "LIMIT = 3\npytest_plugins = ['tests.unit.plug']")], {"tests/unit/test_box.py", "tests/unit/test_boxed.py", "tests/unit/test_below.py"}, False, None),
    "helper-edit": ("support", [_sub("tests/support.py", "return 1\n\n\nclass", "return 5\n\n\nclass")], {"tests/test_mention.py"}, True, None),
    "helper-private-method": ("support", [_sub("tests/support.py", "return 2", "return 7")], set(), True, None),
    "helper-deleted": ("support", [_sub("tests/support.py", "def build():\n    return 1\n\n\n", "")], set(), True, None),
    "helper-module-removed": ("support", [_remove("tests/support.py")], set(), True, None),
    "export-rebound": ("export", [_sub("dev/facade.py", "from dev.middle import result", "from dev.component import result")], {"tests/test_facade.py"}, False, None),
    "all-entry-lost": ("export", [_sub("dev/facade.py", "__all__ = ['result']", "__all__ = []")], set(), True, None),
    "becomes-opaque": ("opaque", [_sub("dev/other.py", "def plain():", "def plain(:")], "rest", True, None),
    "was-opaque": ("opaque", [_sub("dev/other.py", "def plain():", "def plain(:"), "SWAP"], "rest", True, None),
    "declared-refused": ("opaque", [_put("templates/mod.py", b'"""Mod.\n\nPromises:\n"""\n')], "rest", True, None),
    "conftest-opaque": ("support", [_sub("tests/unit/conftest.py", "def box():", "def box(:")], set(), True, None),
    "data-guarded": ("data", [_put("dev/data.json", b'{"a": 1}\n')], set(), True, None),
    "data-in-text": ("data", [_put("dev/text.json", b'{"a": 1}\n')], set(), True, "text"),
    "data-in-text-off": ("data", [_put("dev/text.json", b'{"a": 1}\n')], set(), False, None),
    "listed-folder": ("data", [_put("docs/page.txt", b"changed\n")], set(), True, None),
    "root-file": ("data", [_put("README.md", b"# Changed\n")], set(), True, None),
    "markdown-prose": ("data", [_put("docs/guide.md", b"# Changed\n")], set(), True, None),
    "markdown-irregular": ("data", [_put("docs/guide.md", (b"# Changed\n", "md-other"))], set(), True, None),
    "broad": ("data", [_put("docs/page.txt", b"changed\n")], set(), True, "broad"),
    "declared-comment": ("declared", [_sub("templates/docs/guide.md", "It guides.", "It guides well.")], set(), True, None),
    "declared-added": ("declared", [_put("templates/docs/extra.md", b"<!-- promises: It adds. -->\n")], set(), True, None),
    "declared-unreadable": ("declared", [_sub("templates/orphan.md", "<!-- promises: Nobody guards it. -->", "<!-- promises: a -->\n<!-- promises: b -->")], set(), True, None),
    "owner-body": ("body", [_sub("dev/component.py", "    return 1\n", "    return 11\n")], set(), True, None),
    "whole-file-body": ("file", [_sub("dev/whole.py", "return 4", "return 44")], set(), True, None),
    "private-body": ("body", [_sub("dev/component.py", "return result() + 1", "return result() + 2")], set(), False, None),
    "member-promise": ("promise", [_sub("dev/model.py", "- Halve the value.", "- Halve the input.")], set(), True, None),
    # A new block makes its callers' guards stale without selecting them.
    "promise-added-caller": ("promise", [_sub("dev/caller.py", "def read():\n", 'def read():\n    """Read.\n\n    Promises:\n    - Return one.\n    """\n')], {"tests/test_outer.py"}, True, None),
}


def _key_stale(config, edits, configChange=None):
    """Return ``(selected, stale)`` for one edit: what ``select`` names, and what a key comparison would."""
    config = {**config, "broad_folders": ["unit"]} if configChange == "broad" else config
    config = {**config, "text_guards": True} if configChange == "text" else config
    before = _key_files()
    after = _key_files()
    for edit in edits:
        if edit == "SWAP":
            before, after = after, before
            continue
        edit(after)
    oldTree, oldIds = _key_inputs(config, before)
    newTree, newIds = _key_inputs(config, after)
    selected = set(select.select_tests(oldTree, newTree, config)["selected"])
    oldKeys = graph_keys.result_keys(oldTree, oldIds, config)
    newKeys = graph_keys.result_keys(newTree, newIds, config)
    stale = {test for test in newKeys
             if test not in oldKeys or graph_keys.key_mismatch(oldKeys[test], newKeys[test])}
    return selected, stale, set(newKeys)


# Parity case id: the exact tests its edit selects. Changing an expectation needs a proposal and a
# Maintainer Decision (dev/rules/protected-surfaces.md).
_ROUTES = {
    # A code edit selects the guards that name the function or its file.
    "owner-body": {"tests/test_target.py", "tests/test_facade.py"},
    # An edit to an unguarded private helper selects nothing.
    "private-body": set(),
    # A promise change reaches one call deep, through a literal-path load, counting a caller's whole-file guard.
    "promise-edit": {"tests/test_target.py", "tests/test_caller.py", "tests/test_facade.py", "tests/test_loader.py"},
    # An added block selects its own guards and the tests with no list that reach it.
    "promise-added": {"tests/test_plain.py", "tests/test_importer.py"},
    # An added block leaves its callers' guards out.
    "promise-added-caller": {"tests/test_caller.py"},
    # A method's block change reaches a sibling method that calls it.
    "member-promise": {"tests/test_execute.py"},
    # A top-of-file block selects the file's guards.
    "module-block": {"tests/test_whole.py"},
    # A document edit selects the document's guards.
    "markdown-prose": {"tests/test_prose.py"},
    # An edit to a tracked program a MATLAB entry names (its project ``python``) selects the MATLAB tests.
    "matlab-program-input": {"tests/matlab/testRecharge.m"},
}


def _check_key_selection(case, config):
    _kind, edits, extra, mustSelect, configChange = _KEY_CASES[case]
    selected, stale, tests = _key_stale(config, edits, configChange)
    assert not mustSelect or selected, "select picks nothing, so the case checks nothing"
    assert selected <= stale, f"select picked files whose key did not change: {sorted(selected - stale)}"
    expected = tests - selected if extra == "rest" else extra
    assert stale - selected == expected, sorted((stale - selected) ^ expected)
    return selected


@pytest.mark.parametrize("case", [case for case in _KEY_CASES if case not in _ROUTES])
def test_select_picks_only_files_whose_key_changes(case, config):
    _check_key_selection(case, config)


def _program_input_selection(config, root):
    """Select for an edit to a MATLAB entry's tracked ``python`` program, whose two versions ``root``'s Git holds."""
    program = "tools/python"
    entry = {"tests": "tests/matlab", "setup": "setup.m", "canaries": ["tests/matlab/testRecharge.m"],
             "python": program}
    matlab = {**config, "root": root, "plugins": {**config["plugins"], "matlab": entry},
              "rootFiles": config["rootFiles"] | {"setup.m", program}}
    before = {"setup.m": b"function setup\nend\n", program: b"#!/bin/sh\n",
              "tests/matlab/testRecharge.m": (b"function tests = testRecharge\ntests = functiontests(localfunctions);\n"
                                              b"end\nfunction testOne(testCase)\nend\n")}
    after = {**before, program: b"#!/bin/sh\nexit 0\n"}
    _git(root, "init", "-q")
    for raw in (before[program], after[program]):
        subprocess.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=raw, check=True,
                       capture_output=True)
    oldTree, _ids = _key_inputs(matlab, before)
    newTree, _ids = _key_inputs(matlab, after)
    assert not select.select_tests(oldTree, oldTree, matlab)["selected"]
    return set(select.select_tests(oldTree, newTree, matlab)["selected"])


@pytest.mark.parametrize("case", list(_ROUTES))
def test_each_selection_route_selects_exactly_its_tests(case, config, tmp_path):
    if case == "matlab-program-input":
        selected = _program_input_selection(config, tmp_path)
    else:
        selected = _check_key_selection(case, config)
    assert selected == _ROUTES[case], sorted(selected ^ _ROUTES[case])


def test_result_keys_do_not_depend_on_ast_dump(config, monkeypatch):
    tree, ids = _key_inputs(config, _key_files())
    keys = graph_keys.result_keys(tree, ids, config)
    assert keys[TARGET]
    monkeypatch.setattr(ast, "dump", lambda *args, **kwargs: "")
    assert graph_keys.result_keys(tree, ids, config) == keys


def test_key_comparison_names_each_difference():
    blob = "a" * 40
    stored = {"graph:key": "1", "test:t": "1" * 64, "file:gone": blob, "body:b": "2" * 64}
    current = {"graph:key": "1", "test:t": "4" * 64, "file:new": blob, "guard:g": "unresolved",
               "body:b": "2" * 64, "opaque:o": "unverified:" + blob}
    assert set(graph_keys.key_mismatch(stored, current)) == {"test:t", "file:gone", "file:new", "guard:g", "opaque:o"}
    changed = graph_keys.key_mismatch(stored, dict(stored, **{"test:t": "4" * 64}))
    removed = graph_keys.key_mismatch(stored, {name: value for name, value in stored.items() if name != "file:gone"})
    added = graph_keys.key_mismatch(stored, dict(stored, **{"file:extra": blob}))
    assert (changed, removed, added) == (["test:t"], ["file:gone"], ["file:extra"])
    # A current value that cannot be compared differs even when it equals the stored one.
    assert graph_keys.key_mismatch({"declared:d": "unverified:" + blob}, {"declared:d": "unverified:" + blob}) == ["declared:d"]
    assert graph_keys.key_mismatch({"guard:g": "unresolved"}, {"guard:g": "unresolved"}) == ["guard:g"]
    assert graph_keys.key_mismatch({"graph:key": "1"}, {"graph:key": "1"}) == []


def test_every_line_of_a_support_file_is_in_exactly_one_entry():
    from dev.tools._test_graph.languages.python import reader as python_reader

    raw = (b"import os, sys\nA = 1; B = 2\nif os:\n    C = 3\nelse:\n    D = 4\n"
           b"# note\n\n@decorate\ndef f():\n    return A\n\n\nX['k'] = 1\nA = 5\n")
    layout = python_reader.source_layout(raw)
    assert layout is not None
    groups, rest = python_reader.line_groups(layout)
    assert groups and rest
    numbers = [number for covered in groups.values() for number in covered] + list(rest)
    assert sorted(numbers) == list(range(1, len(layout["lines"]) + 1))


def test_whole_file_guard_without_a_promise_block_keys_on_the_file(project):
    probe = "tests/test_whole_file.py"
    (project / "notes").mkdir()
    (project / "notes/plan.md").write_text("one\n", encoding="utf-8")
    (project / probe).write_text(
        '"""Whole-file guards.\n\nGuards:\n- notes/plan.md\n- notes/missing.md\n"""\n\ndef test_it():\n    pass\n',
        encoding="utf-8")
    _commit_fixture(project, "notes", probe)
    config = graph_config.load_config(project / "dev/tools")

    def key():
        tree, ids = trees.read_worktree(project, config)
        return graph_keys.result_keys(tree, ids, config)[probe]

    saved = key()
    assert saved["guard:notes/missing.md"] == "unresolved"
    assert saved["guard:notes/plan.md"] != "unresolved"
    # The missing path fails closed; the file guard alone reads green after a pass and stale after an edit.
    assert graph_keys.key_mismatch(saved, key()) == ["guard:notes/missing.md"]
    (project / "notes/plan.md").write_text("two\n", encoding="utf-8")
    assert "guard:notes/plan.md" in graph_keys.key_mismatch(saved, key())


def test_comment_and_blank_line_edits_leave_a_python_key_unchanged(project):
    config = graph_config.load_config(project / "dev/tools")
    component = project / "dev/component.py"
    component.write_text('"""Docs."""\n\ndef result():\n    return 1\n', encoding="utf-8")

    def keys():
        tree, ids = trees.read_worktree(project, config)
        return graph_keys.result_keys(tree, ids, config)[TARGET], ids

    saved, ids = keys()
    assert saved["file:dev/component.py"] != ids["dev/component.py"]
    component.write_text('# a new comment\n"""Docs."""\n\n\n# another, \u00e9\ndef result():  # trailing\n'
                         '\n    return 1\n\n', encoding="utf-8")
    edited, edited_ids = keys()
    assert edited_ids["dev/component.py"] != ids["dev/component.py"]  # the bytes did change
    assert graph_keys.key_mismatch(saved, edited) == []
    component.write_text('"""Docs, changed."""\n\ndef result():\n    return 1\n', encoding="utf-8")
    assert "file:dev/component.py" in graph_keys.key_mismatch(saved, keys()[0])  # a docstring edit still reruns
    component.write_text('"""Docs."""\n\ndef result():\n    return 2\n', encoding="utf-8")
    assert "file:dev/component.py" in graph_keys.key_mismatch(saved, keys()[0])  # a code edit still reruns
    component.write_text('"""Docs."""\n\ndef result(:\n', encoding="utf-8")
    broken, broken_ids = keys()
    assert broken["file:dev/component.py"] == broken_ids["dev/component.py"]  # a file that does not parse keeps its blob id
    # The test file's own key ignores a comment too (the docstring cut is made after the strip).
    test_file = project / TARGET
    before = keys()[0]
    test_file.write_text(test_file.read_text(encoding="utf-8") + "\n\n# trailing remark\n", encoding="utf-8")
    after = keys()[0]
    assert before["test:" + TARGET] == after["test:" + TARGET]


def test_shipped_templates_select_declared_promises_and_actual_inputs(config):
    template = "templates/skills/_lib/session.py"
    guide = "templates/policy.md"
    guidance = b"<!-- promises: Starts enabled. -->\nExample.\n"
    whole = "tests/test_session_template.py"
    undeclared = "tests/test_undeclared.py"
    incidental = "tests/test_incidental.py"
    original = _promised("session", "Return the session result.")
    files = {
        template: original,
        "templates/skills/_lib/policy.json": b'{"enabled": true}\n',
        "templates/undeclared.py": b"VALUE = 1\n",
        "templates/notes.md": b"Notes.\n",
        guide: guidance,
        TARGET: _guarded(guide),
        NEIGHBOR: _guarded("templates/skills/_lib/**"),
        whole: _guarded(template),
        undeclared: _guarded("templates/undeclared.py"),
        incidental: b'from pathlib import Path\ndef test_it():\n    return "_lib", "session.py", "policy.json", list(Path("templates").iterdir())\n',
        CANARY: _guarded("dev/component.py"),
        "dev/component.py": b"def result():\n    return 1\n",
    }

    def selected(before, after):
        return set(select.select_tests(_key_inputs(config, before)[0], _key_inputs(config, after)[0], config)["selected"])

    for edit in (original.replace(b"return 1", b"return int('1')"), original.replace(b"result.", b"status.")):
        assert selected(files, {**files, template: edit}) == {NEIGHBOR, whole}

    changed = {**files, "templates/skills/_lib/policy.json": b'{"enabled": false}\n',
               "templates/undeclared.py": b"VALUE = 2\n", guide: guidance.replace(b"Example.", b"First.")}
    assert selected(files, changed) == {TARGET, NEIGHBOR, undeclared}
    board = store.empty_board()

    def save(inputs, outcome):
        tree, ids = _key_inputs(config, inputs)
        keys = graph_keys.result_keys(tree, ids, config)
        store.merge_run(board, keys, "", {TARGET: {"outcome": outcome, "seconds": 0, "skipped": 0}}, "fixture")

    def state(inputs):
        tree, ids = _key_inputs(config, inputs)
        return graph_status.board_report(board, tree, ids, config=config)["files"][TARGET]["state"]

    save(changed, "pass")
    assert state(changed) == "green"
    assert state({**changed, guide: guidance.replace(b"Example.", b"Second.")}) == "stale"
    edited = {**changed, guide: guidance.replace(b"enabled", b"disabled")}
    assert selected(changed, edited) == {TARGET}
    del edited[template]
    assert selected(changed, edited) == {TARGET, NEIGHBOR, whole}

    unreadable = {**changed, guide: b"\xff"}
    assert selected(changed, unreadable) == {TARGET}
    save(unreadable, "fail")
    assert state(unreadable) == "stale"
    restored = {**changed, guide: guidance}
    assert state(restored) == "stale"
    assert selected(unreadable, {**restored, "templates/notes.md": b"\xff"}) == {
        TARGET, NEIGHBOR, undeclared, incidental, CANARY, whole}


def test_markdown_edits_use_declared_inputs_and_keep_structural_discovery(project):
    root = project
    document = "docs/notes/guide.md"
    config_file = "docs/notes/policy.json"
    lister = "tests/test_implicit_listing.py"
    (root / document).parent.mkdir()
    for path in (document, config_file, "tests/README.md"):
        (root / path).write_text("before\n", encoding="utf-8")
    for path, guard in ((TARGET, document), (NEIGHBOR, "docs/notes/**")):
        (root / path).write_text(
            f'"""Guards:\n- {guard}\n"""\ndef test_example():\n    pass\n', encoding="utf-8")
    (root / lister).write_text(
        'from pathlib import Path\n'
        'def test_mentions_filenames():\n'
        '    return "docs/notes/guide.md", "docs/notes/policy.json", "README.md", list(Path("docs").iterdir())\n',
        encoding="utf-8")
    _commit_fixture(root, "docs", "tests")
    original = trees.verify_revision(root, "HEAD")
    config = graph_config.load_config(root / "dev/tools")
    seed, seed_ids = trees.read_worktree(root, config)
    keys = graph_keys.result_keys(seed, seed_ids, config)
    folder = store.find_store(root, create=True)
    passed = {"outcome": "pass", "skipped": 0, "seconds": 0}
    assert store.write_board(folder, lambda board: store.merge_run(
        board, keys, original, dict.fromkeys((CANARY, TARGET, NEIGHBOR), passed), "fixture"), config=config)

    (root / document).write_text("after\n", encoding="utf-8")
    (root / "tests/README.md").write_text("after\n", encoding="utf-8")
    assert set(_command(root, "select")[0].splitlines()) == {TARGET, NEIGHBOR}

    board = store.read_board(folder, config=config)
    live, ids = trees.read_worktree(root, config)
    states = graph_status.board_report(board, live, ids, config=config)["files"]
    assert states[TARGET]["state"] == states[NEIGHBOR]["state"] == "stale"  # their guarded documents changed
    assert states[CANARY]["state"] == "green"

    # A listing call must take a path built from the folder name; a bare "docs" string does not count.
    listers = {
        "tests/test_lists_name.py": 'ASSETS = ROOT / "docs" / "assets"\ndef test_x():\n    return ASSETS.glob("*")\n',
        "tests/test_lists_pattern.py": 'import glob\ndef test_x():\n    return glob.glob("docs/*.svg")\n',
        "tests/test_lists_other.py": 'from pathlib import Path\ndef test_x():\n    return "docs", list(Path("data").iterdir())\n',
    }
    for path, body in listers.items():
        (root / path).write_text(body, encoding="utf-8")
    _commit_fixture(root, "tests")
    (root / config_file).write_text("changed data\n", encoding="utf-8")
    chosen = set(_command(root, "select")[0].splitlines())
    assert lister in chosen
    assert {"tests/test_lists_name.py", "tests/test_lists_pattern.py"} <= chosen
    assert "tests/test_lists_other.py" not in chosen
    for path in listers:
        (root / path).unlink()
    (root / document).unlink()
    assert lister in _command(root, "select")[0].splitlines()
    oid = subprocess.check_output(["git", "rev-parse", f"HEAD:{document}"], cwd=root, text=True).strip()
    _git(root, "update-index", "--cacheinfo", f"120000,{oid},{document}")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Change only the document's Git file type")
    assert lister in _command(root, "select", original, "HEAD")[0].splitlines()


def test_preview_is_read_only_and_whole_graph_follows_the_routine_limit(project):
    files = [CANARY, TARGET, NEIGHBOR, "tests/test_other_a.py", "tests/test_other_b.py"]
    for path in files[-2:]:
        _write(project, path, _guarded("dev/component.py"))
    _commit_fixture(project, "tests")
    at_limit, _ = _command(project, "run", "--preview", "--full")
    assert "maintainer-approved" not in at_limit
    _set_routine_limit(project, 5)
    _commit_fixture(project, "pyproject.toml")
    still_at_limit, _ = _command(project, "run", "--preview", "--full")
    assert "maintainer-approved" not in still_at_limit
    _set_routine_limit(project, 4)
    _commit_fixture(project, "pyproject.toml")
    preview, _ = _command(project, "run", "--preview", "--full")
    assert "initial launches require --maintainer-approved" in preview
    _, refused = _command(project, "run", "--full", status=4)
    assert "refused before launch" in refused
    assert "5 test files exceed the routine limit of 4" in refused
    assert "named --files" not in refused
    _, named = _command(project, "run", "--files", *files, status=4)
    assert "named --files" in named
    assert not (project / ".git/test-graph").exists()


def test_command_wide_summarize_memo(project, monkeypatch):
    from dev.tools._test_graph.languages.python import reader as py_reader

    component = project / "dev/component.py"
    component.write_text(component.read_text(encoding="utf-8").replace("return 1", "return 2"), encoding="utf-8")

    seen = []
    original_summarize = py_reader.summarize

    def tracking_summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
        seen.append((path, bool(declarations), bool(isTest)))
        return original_summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)

    monkeypatch.setattr(py_reader, "summarize", tracking_summarize)

    out1 = io.StringIO()
    err1 = io.StringIO()
    assert cli.main(["select", "HEAD"], out=out1, err=err1, start=project) == 0
    assert {CANARY, TARGET}.issubset(out1.getvalue().splitlines())
    assert seen.count((CANARY, False, True)) == 1
    assert seen.count((TARGET, False, True)) == 1

    out2 = io.StringIO()
    err2 = io.StringIO()
    assert cli.main(["select", "HEAD"], out=out2, err=err2, start=project) == 0
    assert {CANARY, TARGET}.issubset(out2.getvalue().splitlines())
    assert seen.count((CANARY, False, True)) == 2
    assert seen.count((TARGET, False, True)) == 2


def test_facts_cache_hits_for_every_summarize_reader(project, monkeypatch):
    samples = {
        "python": "tests/test_public.py",
        "matlab": "tests/testPublic.m",
        "java": "tests/PublicTest.java",
        "julia": "test/test_public.jl",
        "c": "tests/test_public.c",
        "cpp": "tests/test_public.cpp",
        "fortran": "tests/test_public.f90",
        "javascript": "tests/public.test.js",
        "r": "tests/test-public.R",
        "rust": "tests/test_public.rs",
    }
    config = graph_config.load_config(project / "dev/tools")
    folder = store.find_store(project, create=True)
    inputs, cold_calls = {}, []
    for language, name in samples.items():
        reader = languages.reader_for(name)
        assert reader is not None
        raw = (ROOT / "reference-model" / language / name).read_bytes()
        inputs[name] = (reader, raw)

        def count(path, *args, summarize=reader.summarize, **kwargs):
            cold_calls.append(path)
            return summarize(path, *args, **kwargs)

        monkeypatch.setattr(reader, "summarize", count)

    def summarize():
        return {name: languages.summarize(reader, name, raw, config, isTest=True)
                for name, (reader, raw) in inputs.items()}

    with languages.reuse_source_analysis(), store.persisted_facts(project):
        cold = summarize()
    assert cold_calls == list(inputs) and all(fact is not None for fact in cold.values())
    assert (folder / "facts.json").is_file()

    cold_calls.clear()
    with languages.reuse_source_analysis(), store.persisted_facts(project, writable=False):
        assert summarize() == cold
    assert not cold_calls


@pytest.mark.parametrize("case", [
    "changed_bytes",
    "changed_settings",
    "changed_interpreter",
    "changed_needles",
    "corrupt_json",
    "changed_cached_value",
    "wrong_format",
    "symlink_facts_file",
])
def test_facts_cache_invalidates_and_fails_closed(project, monkeypatch, case):
    root = project
    (root / ".git/test-graph").mkdir(parents=True, exist_ok=True)
    facts_path = root / ".git/test-graph/facts.json"

    def run_cmd(*args):
        out, err = io.StringIO(), io.StringIO()
        rc = cli.main(list(args), out=out, err=err, start=root)
        return rc, out.getvalue(), err.getvalue()

    def nocache_selection_and_keys():
        cfg = graph_config.load_config(root)
        old_tree, _ = select.read_revision(root, trees.verify_revision(root, "HEAD"), cfg)
        tree, ids = trees.read_worktree(root, cfg)
        with languages.reuse_source_analysis():
            sel = select.select_tests(old_tree, tree, cfg, True)
            keys = graph_keys.result_keys(tree, ids, cfg)
        return sel, keys

    if case == "changed_needles":
        pyproject = root / "pyproject.toml"
        pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
            "text_guards = false", "text_guards = true", 1), encoding="utf-8")
        (root / "docs/other.txt").write_text("v1\n", encoding="utf-8")
        (root / "tests/test_needle.py").write_text(
            'def test_reads():\n    assert "docs/future_needle.txt" != ""\n', encoding="utf-8")
        _commit_fixture(root, "pyproject.toml", "docs/other.txt", "tests/test_needle.py")
        # Warm cache via result_keys while docs/future_needle.txt does not yet exist in tree (needles omits it).
        cfg = graph_config.load_config(root)
        tree1, ids1 = trees.read_worktree(root, cfg)
        with languages.reuse_source_analysis(), store.persisted_facts(root):
            graph_keys.result_keys(tree1, ids1, cfg)
        assert facts_path.is_file()
        # Add docs/future_needle.txt without changing test_needle.py bytes: only needles changes.
        (root / "docs/future_needle.txt").write_text("data\n", encoding="utf-8")
        _commit_fixture(root, "docs/future_needle.txt")
        (root / "docs/future_needle.txt").write_text("changed\n", encoding="utf-8")
        rc, sel_out, err_sel = run_cmd("select", "HEAD")
        assert rc == 0, err_sel
        expected_sel, expected_keys = nocache_selection_and_keys()
        assert sel_out.splitlines() == expected_sel["selected"]
        assert "tests/test_needle.py" in sel_out.splitlines()
        cfg = graph_config.load_config(root)
        tree2, ids2 = trees.read_worktree(root, cfg)
        with languages.reuse_source_analysis(), store.persisted_facts(root, writable=False):
            actual_keys = graph_keys.result_keys(tree2, ids2, cfg)
        assert actual_keys == expected_keys
        assert "data:docs/future_needle.txt" in actual_keys["tests/test_needle.py"]
        return

    config = graph_config.load_config(root / "dev/tools")
    original = b"def result():\n    return 1\n"
    files = {
        "dev/component.py": original,
        TARGET: _guarded("dev.component.result"),
        NEIGHBOR: _guarded(),
    }
    old_tree, _ = _key_inputs(config, files)
    files["dev/component.py"] = original.replace(b"return 1", b"return 2")

    def projection():
        tree, ids = _key_inputs(config, files)
        chosen = select.select_tests(old_tree, tree, config)["selected"]
        return chosen, graph_keys.result_keys(tree, ids, config)

    with languages.reuse_source_analysis(), store.persisted_facts(root):
        assert projection()[0] == [TARGET]
    assert facts_path.is_file()

    if case == "changed_bytes":
        files["dev/component.py"] = b"def result():\r\n    return 3\r\n"
    elif case == "changed_settings":
        pyproject = root / "pyproject.toml"
        pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
            'roots = [', 'pythonpath = ["dev"]\nroots = [', 1), encoding="utf-8")
        config = graph_config.load_config(root / "dev/tools")
    elif case == "changed_interpreter":
        monkeypatch.setattr(languages, "interpreter_version", lambda: "3.99.0.final.0")
    elif case == "corrupt_json":
        facts_path.write_text("{not valid json", encoding="utf-8")
        before = facts_path.read_bytes()
        assert run_cmd("coverage", "--current")[0] == 0
        assert facts_path.read_bytes() == before
    elif case == "changed_cached_value":
        data = json.loads(facts_path.read_text(encoding="utf-8"))
        assert data["entries"]
        for row in data["entries"].values():
            row["v"] = 0
        facts_path.write_text(json.dumps(data), encoding="utf-8")
    elif case == "wrong_format":
        facts_path.write_text(json.dumps({"format": 999, "entries": {}}),
                              encoding="utf-8")
    elif case == "symlink_facts_file":
        outside = project / "outside-facts.json"
        outside.write_text("sentinel", encoding="utf-8")
        facts_path.unlink()
        make_symlink(facts_path, outside)

    with languages.reuse_source_analysis():
        expected = projection()
    with languages.reuse_source_analysis(), store.persisted_facts(root):
        assert projection() == expected

    if case == "symlink_facts_file":
        assert facts_path.is_symlink()
        assert outside.read_text(encoding="utf-8") == "sentinel"


def test_the_interpreter_version_names_every_part_of_the_running_python(monkeypatch):
    from types import SimpleNamespace

    base = dict(major=3, minor=13, micro=1, releaselevel="final", serial=0)
    monkeypatch.setattr(languages, "sys", SimpleNamespace(version_info=SimpleNamespace(**base)))
    first = languages.interpreter_version()
    for part, other in (("major", 4), ("minor", 14), ("micro", 2), ("releaselevel", "candidate"), ("serial", 1)):
        monkeypatch.setattr(languages, "sys", SimpleNamespace(version_info=SimpleNamespace(**{**base, part: other})))
        assert languages.interpreter_version() != first, part


def test_each_cached_reader_call_gives_what_the_reader_gives_cold_remembered_and_from_disk(config):
    path = "tests/test_cached.py"
    raw = (b'"""Guards:\n- dev.component.result\n"""\nfrom dev.component import result\n\n\n'
           b'def test_it():\n    """Promises:\n    - It works.\n    """\n    assert result()\n')
    reader = languages.reader_for(path)
    layout = reader.source_layout(raw)
    calls = {
        "definition_digests": (lambda: languages.definition_digests(reader, path, raw, config, promises=True),
                               lambda: reader.definition_digests(raw, promises=True)),
        "block_digests": (lambda: languages.block_digests(reader, path, raw, config), lambda: reader.block_digests(raw)),
        "file_digest": (lambda: languages.file_digest(reader, path, raw, "blob", config),
                        lambda: reader.file_digest(path, raw, "blob")),
        "guard_declaration": (lambda: languages.guard_declaration(reader, path, raw, config),
                              lambda: reader.guard_declaration(raw, config)),
        "test_hash": (lambda: languages.test_hash(reader, path, raw, config), lambda: reader.test_hash(raw, layout)),
        "owner_hash": (lambda: languages.owner_hash(reader, path, raw, "test_it", config, {}),
                       lambda: reader.owner_hash(layout, "test_it")),
    }
    expected = {name: direct() for name, (_, direct) in calls.items()}
    assert all(value is not None for value in expected.values())
    assert {name: cached() for name, (cached, _) in calls.items()} == expected      # no analysis scope
    cache = languages.FactCache(python_version=languages.interpreter_version())
    with languages.reuse_source_analysis():
        languages.attach_fact_cache(cache)
        assert {name: cached() for name, (cached, _) in calls.items()} == expected  # computed and stored
        assert {name: cached() for name, (cached, _) in calls.items()} == expected  # remembered
    saved = languages.FactCache.from_data(json.loads(cache.to_bytes()), python_version=languages.interpreter_version())
    assert len(saved.entries) == len(calls)
    assert not languages.FactCache.from_data({**json.loads(cache.to_bytes()), "readers": -1},
                                             python_version=languages.interpreter_version()).entries
    with languages.reuse_source_analysis():
        languages.attach_fact_cache(saved)
        assert {name: cached() for name, (cached, _) in calls.items()} == expected  # read back from disk
    assert languages.test_hash(reader, path, None, config) is None
    assert languages.test_hash(reader, path, raw, config, opaque=True) is None
    assert languages.owner_hash(reader, path, None, "test_it", config) is None
    assert languages.file_digest(reader, path, None, "blob", config) == reader.file_digest(path, None, "blob")


def test_init_convert_moves_an_older_python_table_and_refuses_a_commented_multiline_key(tmp_path):
    root = tmp_path
    _init_project(root)
    old = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    table = old.partition("\n[tool.test_graph_roster]")[0]
    table = table.partition("\n[tool.test_graph.plugins.python]")[0]
    table += '\npytest_config = "pyproject.toml"\ncanary_folders = ["unit"]\nhost_marker = "native"\n'
    (root / "pyproject.toml").write_text(table, encoding="utf-8")
    with pytest.raises(ValueError, match="plugins"):
        graph_config.load_config(root)
    _, written, _ = initialize.convert_table(root)
    assert written
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.test_graph.plugins.python]" in text
    assert text.count("pytest_config") == 1
    commented = table.replace('canary_folders = ["unit"]', 'canary_folders = [\n    "unit",  # first\n]')
    (root / "pyproject.toml").write_text(commented, encoding="utf-8")
    _, written, shown = initialize.convert_table(root)
    assert not written and "[tool.test_graph.plugins.python]" in shown
    assert (root / "pyproject.toml").read_text(encoding="utf-8") == commented
