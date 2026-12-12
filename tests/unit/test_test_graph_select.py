"""Graph selection, input reading and coverage on small trees.

Guards:
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.select.init_table
- dev.tools._test_graph.core.select.load_config
- dev.tools._test_graph.core.select.read_worktree
- dev.tools._test_graph.core.select.select_tests
- dev.tools._test_graph.core.store.environment_fingerprint
- dev.tools._test_graph.core.coverage.report
- dev.tools._test_graph.languages.markdown.reader.read_document
- dev.tools._test_graph.languages.python.reader.definition_digests
- dev/tools/_test_graph/languages/python/environment.py

Whole-file guard reasons:
dev/tools/_test_graph/languages/python/environment.py — its observation controls the settings fingerprint.
"""

import ast
import io
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from dev.tools._test_graph.core import cli, select
from tests._graph_fixture import _commit_fixture, _git
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
CANARY = "tests/unit/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"


@pytest.fixture
def config():
    return select.load_config(ROOT / "dev/tools")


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


@pytest.mark.parametrize("case", ["existing-table", "linked-pyproject", "no-tests", "bad-pythonpath"])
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
    if case == "bad-pythonpath":
        select.init_table(root)
        text = (root / "pyproject.toml").read_text(encoding="utf-8")
        (root / "pyproject.toml").write_text(text.replace('pythonpath = ["src"]', 'pythonpath = ["../src"]'),
                                             encoding="utf-8")
        with pytest.raises(ValueError, match="pythonpath"):
            select.load_config(root)
        return
    with pytest.raises(ValueError):
        select.init_table(root)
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
        select.init_table(root)
        assert '{path = "tests", kind = "tests"}' in pyproject.read_text(encoding="utf-8")
        return
    if refusal:
        with pytest.raises(ValueError, match=refusal):
            select.init_table(root)
        assert pyproject.read_bytes() == before and not (root / "tests/canary").exists()
        return
    select.init_table(root)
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
        '"""Broad guard fixture.\n\nGuards:\n- dev/tools/\n"""\n'
        'def test_broad_guard():\n    pass\n', encoding="utf-8")
    (project / TARGET).write_text(
        '"""Explicit guard fixture.\n\nGuards:\n- dev.component.result\n"""\n'
        'from dev.component import result\n\ndef test_result():\n    assert result() == 1\n',
        encoding="utf-8")
    _write(project, "dev/tools/_test_graph/core/select.py", b"def load_config():\n    pass\n")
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
    assert "guard-coverage\tdev/tools/_test_graph/core/select.py:load_config\tbroader-folder-guard" in report
    assert not (project / ".git/test-graph").exists()
    assert not (project / "target-ran").exists()


def test_coverage_compares_two_commits_across_a_committed_rename(project):
    _git(project, "mv", NEIGHBOR, "tests/test_renamed_neighbor.py")
    _commit_fixture(project, "tests")
    out, _ = _command(project, "coverage", "HEAD~1", "HEAD")
    assert "tests/test_renamed_neighbor.py" in out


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
        TARGET: b'from dev.fixture_api import public\ndef test_public():\n    assert public() == 1\n',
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
    from dev.tools._test_graph.core import store

    pyproject = project / 'pyproject.toml'
    base = pyproject.read_text(encoding='utf-8')

    def measured():
        config = select.load_config(project / 'dev/tools')
        return config['hash'], config['settingsHash'], store.environment_fingerprint(project, config=config)

    plain = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_one"]\n', encoding='utf-8')
    with_table = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_two"]\n', encoding='utf-8')
    assert measured() == with_table == plain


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


def test_a_folder_guard_selects_for_any_file_in_a_code_root_folder_and_coverage_agrees(project):
    guarded = "tests/test_pkg_folder.py"
    other = "tests/test_other_folder.py"
    member = {"dev/pkg/a.py": (b"VALUE = 1\n", b"VALUE = 2\n"),
              "dev/pkg/data.json": (b"{}\n", b'{"x": 1}\n')}
    for path, (original, _) in member.items():
        _write(project, path, original)
    _write(project, "dev/other/a.py", b"VALUE = 1\n")
    _write(project, guarded, _guarded("dev/pkg/"))
    _write(project, other, _guarded("dev/other/"))
    _commit_fixture(project, "dev", "tests")
    cfg = select.load_config(project / "dev/tools")
    before, _ = select.read_worktree(project, cfg)
    for path, (original, edited) in member.items():
        _write(project, path, edited)
        after, _ = select.read_worktree(project, cfg)
        assert select.select_tests(before, after, cfg)["selected"] == [guarded]
        _write(project, path, original)
    listing = dict(line.split("\t") for line in _command(project, "lookup", "dev/pkg/a.py")[0].splitlines())
    assert "guard" in listing[guarded].split(",")
    assert other not in listing


def test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else(config):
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
        "tests/test_other.py": "- dev.other.thing",
        "tests/test_folder.py": "- dev/",
        "tests/test_dotted.py": "- dev.hubmod.work",
        "tests/test_unparsed.py": "- dev.other.thing\n- this line is not an entry!",
    }
    before = {module: hub("Return one."), "dev/other.py": b"def thing():\n    return 1\n"}
    before.update({path: test_file(guards) for path, guards in tests.items()})

    promised = {**before, module: hub("Return an integer.")}
    verdict = select.select_tests(before, promised, config)
    assert sorted(verdict["selected"]) == sorted(set(tests) - {"tests/test_other.py"})
    assert verdict["trusted"] == {module: ["tests/test_other.py"]}

    # test_unparsed is picked only because its bad line is recorded under select.

    body = {**before, module: hub("Return one.", result="2")}
    verdict = select.select_tests(before, body, config)
    assert "tests/test_other.py" not in verdict["selected"]
    assert verdict["trusted"] == {}


# Files that a test guards whole and that carry no promise block yet. The Maintainer's rule is that a file
# guarded whole needs a promise block. The list starts as the block-less Python and Markdown rows of the
# guard table (promise-blocks plan 1, appendix), plus two files guarded whole since it was measured. It
# only shrinks: plan 2 removes an entry in the same commit that adds the file's block or drops its last
# whole guard, and deletes this constant when it is empty.
_WHOLE_GUARDS_AWAITING_BLOCKS = frozenset({
    "dev/modules/model-selection.md",
    "templates/modules/default-on/measurements.py",
    "templates/modules/default-on/token_budget.py",
    "templates/modules/default-on/verify_counts.py",
    "dev/plans/_template.md",
    "dev/proposals/_template.md",
    "dev/release/gitleaks-version-support.md",
    "dev/tools/_test_graph/core/certify.py",
    "dev/tools/_test_graph/languages/python/environment.py",
    "templates/core/CHANGELOG.md",
    "templates/core/dev/README.md",
    "templates/core/dev/upstream/foldback.md",
    "templates/modules/default-on/documentation_plan_template.md",
    "templates/modules/team-gated/dual-review.md",
    "templates/modules/team-gated/model-selection.md",
    "tests/check_cairn.py",
    "tests/test_verify_counts.py",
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


def _whole_guards_without_blocks(root, config, tracked=None):
    """Return the Python and Markdown files some test under ``root`` guards whole that have no promise block.

    Reads the ``Guards:`` lists with the graph's parser, the Python module block with its definition reader
    and the Markdown block with its document reader. A block with no words in it is no block. With
    ``tracked``, only tracked test files and tracked guarded files count, so a local untracked file
    cannot change the answer.
    """
    from dev.tools._test_graph.core import select
    from dev.tools._test_graph.languages.markdown import reader as markdown_reader
    from dev.tools._test_graph.languages.python import reader as python_reader

    guarded = set()
    for path in sorted((root / config["testsPrefix"].rstrip("/")).rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if tracked is not None and relative not in tracked:
            continue
        if not select.is_test_file(relative, config):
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
            has_block = _has_module_block(raw)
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
    (scratch / "docs/blocked.md").write_text("<!-- promises: it answers -->\n# Page\n", encoding="utf-8")
    (scratch / "docs/bare.md").write_text("# Page\n", encoding="utf-8")
    (scratch / "tests/test_scratch.py").write_text(
        '"""A test.\n\nGuards:\n- dev/blocked.py\n- dev/bare.py\n- dev/empty.py\n- docs/blocked.md\n- docs/bare.md\n"""\n',
        encoding="utf-8")
    assert _whole_guards_without_blocks(scratch, config) == {"dev/bare.py", "dev/empty.py", "docs/bare.md"}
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
    cfg = select.load_config(project / "dev/tools")
    with_exclusions, _ = select.read_worktree(project, cfg)
    without_exclusions, _ = select.read_worktree(project, dict(cfg, unread=(), unreadFiles=frozenset()))
    assert control in with_exclusions
    assert set(planning).isdisjoint(with_exclusions)
    assert set(planning) <= without_exclusions.keys()
