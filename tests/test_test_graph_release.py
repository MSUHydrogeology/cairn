"""Release decisions on a committed project and its saved graph.

Guards:
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.status.status_command
- dev.tools._test_graph.core.status.with_skip_mark_leftout
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.run.release_only_files
- dev.tools._test_graph.core.release.open_candidate
- dev.tools._test_graph.core.release.run_release
- dev.tools._test_graph.core.release._release_verdict
- dev.tools._test_graph.core.release.run_release_spot_check
- dev.tools._test_graph.core.release.skip_gap
- dev.tools._test_graph.core.release.Candidate.accepts_skip
- dev.tools._test_graph.core.release.native_host
- dev.tools._test_graph.core.scan.test_host
- dev.tools._test_graph.languages.python.marks.file_marks
- dev.tools._test_graph.languages.python.marks.excluded_on_platform
"""

import io
import os
import random
import sys

import pytest

from dev.tools._test_graph.core import environment, release, run, store
from tests._graph_fixture import CANARY, NEIGHBOR, TARGET, _commit_fixture, _fail, _invoke, _record_passes, launches, project


@pytest.fixture(autouse=True)
def _in_process_candidate(monkeypatch):
    # The in-process graph lives outside the fixture. Its installed origins are checked at release.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setattr(release, "lock_report", lambda root, entries: {"present": False, "missing": []})


def test_ordinary_skip_leaves_a_required_gap_in_both_release_commands(project, launches):
    skipped = "tests/test_skipped.py"
    (project / skipped).write_text(
        'import os\nimport pytest\n'
        f'pytestmark = pytest.mark.skipif(os.name == {os.name!r}, reason="this host")\n'
        'def test_never():\n    assert False\n', encoding="utf-8")
    for name in ('graph_accepted.txt', 'board_accepted.txt'):
        (project / 'tests' / name).write_text(f'* {skipped} legacy entry\n', encoding='utf-8')
    _commit_fixture(project, skipped, 'tests/graph_accepted.txt', 'tests/board_accepted.txt')

    _invoke(project, "run", "--files", CANARY, NEIGHBOR)
    launches.clear()
    _invoke(project, "run", "--files", skipped, TARGET)
    assert launches == [[TARGET]]
    report, _ = _invoke(project, "status")
    assert skipped in report

    launches.clear()
    verdict, _ = _invoke(project, "run", "--release", status=1)
    assert f"  {skipped} — stale" in verdict.replace("\\", "/")
    spot, _ = _invoke(project, "run", "--release-spot-check", "--seed", "6", status=1)
    assert f"  {skipped} — stale" in spot.replace("\\", "/") and "PASS" not in spot
    assert not launches


def test_release_reuses_green_files_samples_a_rounded_tenth_and_leaves_the_graph_alone(project, monkeypatch):
    launches = []
    failures = set()

    def launch(backend, root, paths, *args, **options):
        launches.append((list(paths), options.get("shuffle_seed")))
        rows = {path: {"outcome": "fail" if path in failures else "pass", "skipped": 0, "seconds": 0}
                for path in paths}
        return int(bool(failures.intersection(paths))), rows

    def fold(backend, root, paths, code, rows, *args, **options):
        return rows, ""

    monkeypatch.setattr(run, "launch_plugin", launch)
    monkeypatch.setattr(run, "fold_plugin", fold)
    extras = [f"tests/test_sample_{i:02}.py" for i in range(8)]
    for path in extras:
        (project / path).write_text("def test_it():\n    pass\n", encoding="utf-8")
    with (project / "pyproject.toml").open("a", encoding="utf-8") as config:
        config.write("""
[tool.test_graph_roster]
system_independent = []

[[tool.test_graph_roster.tiers]]
name = "general"
patterns = ["test_*"]

[[tool.test_graph_roster.release_only]]
hosts = ["mac", "linux", "windows"]
reason = "fixture release machinery"
patterns = ["test_neighbor"]
""")
    _commit_fixture(project, "tests", "pyproject.toml")
    roster = sorted([CANARY, TARGET, NEIGHBOR, *extras])
    folder, config = _record_passes(project, *roster)
    stamp = environment.environment_fingerprint(project, config=environment.scope_plugins(config, roster))
    assert store.write_board(folder, lambda board: board["fingerprints"].append(dict(stamp, seq=board["seq"])),
                             config=config)
    candidate = release.open_candidate(project)
    out, err = io.StringIO(), io.StringIO()
    assert release.run_release(candidate, out, err, config=config) == 0, out.getvalue() + err.getvalue()
    assert not launches

    graph = folder / store.GRAPH_NAME
    before = graph.read_bytes()
    sample = sorted(random.Random(6).sample(roster, 2))
    assert NEIGHBOR in sample

    def spot(status):
        board = store.read_board(folder, config=config)
        out, err = io.StringIO(), io.StringIO()
        assert release.run_release_spot_check(candidate, board, folder, 6, out, err, config=config) == status, (
            out.getvalue() + err.getvalue())
        assert launches.pop() == (sample, 6) and not launches
        assert graph.read_bytes() == before
        return out.getvalue()

    spot(0)

    failures.add(NEIGHBOR)
    failed = spot(1)
    assert f"FAIL {NEIGHBOR}" in failed

    (project / TARGET).write_text("def test_it():\n    assert False\n", encoding="utf-8")
    _commit_fixture(project, TARGET)
    out = io.StringIO()
    assert release.run_release(release.open_candidate(project), out, err, config=config) == 1, err.getvalue()
    assert f"  {TARGET} — stale" in out.getvalue().replace("\\", "/") and not launches


def test_protected_skips_need_named_approved_cases_and_must_pass_files_need_a_pass(project):
    node = NEIGHBOR + "::test_other"
    candidate = release.Candidate(None, "", "", "mac", "", frozenset({TARGET, NEIGHBOR}), frozenset({TARGET}),
                                  {node: release.NativeMark("nt", None)}, frozenset({NEIGHBOR}), 4, None,
                                  {"approved_skips": []}, {})
    detail = {"outcome": "skipped", "phase": "setup", "reason": "requires native nt test host",
              "source": {"kind": "mark"}}
    record = {"skipped": 1, "skips": {node: detail}}
    assert not release.skip_gap(candidate, NEIGHBOR, {"state": "skipped", "record": record})
    assert "no passing case" in release.skip_gap(candidate, TARGET, {"state": "skipped", "record": {"skipped": 1}})
    assert "does not name" in release.skip_gap(candidate, NEIGHBOR, {"state": "green", "record": {"skipped": 1}})
    unmarked = NEIGHBOR + "::test_unmarked"
    record = {"skipped": 2, "skips": {node: detail, unmarked: dict(detail, reason="not here")}}
    problem = release.skip_gap(candidate, NEIGHBOR, {"state": "green", "record": record})
    assert unmarked in problem

    # File membership must leave individual case approvals intact on the declared host.
    host = {"darwin": "mac", "linux": "linux", "win32": "windows"}[sys.platform]
    predicate = f"os.name == {os.name!r}"
    reason = "unavailable fixture"
    approved = TARGET + "::test_approved"
    (project / TARGET).write_text(
        f"# Test host: {os.name}\n\nimport os, pytest\n"
        f"pytestmark = pytest.mark.skipif({predicate}, reason={reason!r})\n"
        "def test_approved(): pass\ndef test_unapproved(): pass\n", encoding="utf-8")
    with (project / "pyproject.toml").open("a", encoding="utf-8") as config:
        config.write(
            '\n[tool.test_graph_roster]\nsystem_independent = []\nrelease_only = []\n'
            'tiers = [{name = "security", patterns = ["test_*"]}]\nno_skip_tiers = ["security"]\n'
            f'approved_skips = [{{host="{host}", node="{approved}", reason="{reason}", predicates=["{predicate}"]}}]\n')
    _commit_fixture(project, "pyproject.toml", TARGET)
    declared = release.open_candidate(project)
    assert declared.accepts_skip(approved, reason, "setup", {"kind": "mark"})
    assert not declared.accepts_skip(TARGET + "::test_unapproved", reason, "setup", {"kind": "mark"})


@pytest.mark.parametrize('source,line', [
    ('# Test host: elsewhere\ndef test_it(): pass\n', 1),
    ('# Test host: nt\n# Test host: nt\ndef test_it(): pass\n', 2),
    ('def test_it(): pass\n# Test host: nt\n', 2),
])
def test_preview_refuses_invalid_host_declarations(project, source, line):
    (project / TARGET).write_text(source, encoding='utf-8')
    _commit_fixture(project, TARGET)
    _, err = _invoke(project, 'run', '--preview', '--files', TARGET, status=2)
    assert TARGET in err and f'line {line}' in err


def test_python_opening_host_comment_is_distinct_from_docstring(project):
    other = 'nt' if os.name == 'posix' else 'posix'
    (project / TARGET).write_text(
        f'# Test host: {other}\n\n"""A module."""\ndef test_it(): pass\n', encoding='utf-8')
    (project / NEIGHBOR).write_text(
        f'"""Test host: {other}"""\ndef test_it(): pass\n', encoding='utf-8')
    _commit_fixture(project, TARGET, NEIGHBOR)
    out, _ = _invoke(project, 'run', '--preview', '--files', TARGET, NEIGHBOR)
    assert NEIGHBOR in out and TARGET not in out


def test_must_pass_cannot_be_declared_for_another_host(project):
    with (project / 'pyproject.toml').open('a', encoding='utf-8') as config:
        config.write('\n[tool.test_graph_roster]\nsystem_independent = []\nrelease_only = []\n'
                     'tiers = [{name = "general", patterns = ["test_*"]}]\n'
                     f'must_pass = {{mac = [], linux = [], windows = ["{TARGET}"]}}\n')
    (project / TARGET).write_text('# Test host: posix\ndef test_it(): pass\n', encoding='utf-8')
    _commit_fixture(project, 'pyproject.toml', TARGET)
    for command in (('run', '--release'), ('run', '--release-spot-check', '--seed', '6')):
        _, err = _invoke(project, *command, status=2)
        assert TARGET in err and 'must-pass' in err


def test_legacy_entries_do_not_waive_a_failure(project, launches, monkeypatch):
    for name in ('graph_accepted.txt', 'board_accepted.txt'):
        (project / 'tests' / name).write_text(f'* {TARGET} legacy entry\n', encoding='utf-8')
    _commit_fixture(project, 'tests/graph_accepted.txt', 'tests/board_accepted.txt')
    _invoke(project, 'run', '--files', CANARY, NEIGHBOR)
    _fail(monkeypatch, TARGET)
    _invoke(project, 'run', '--files', TARGET, status=1)
    _invoke(project, 'status', status=1)
    for command in (('run', '--release'), ('run', '--release-spot-check', '--seed', '6')):
        out, _ = _invoke(project, *command, status=1)
        assert TARGET in out


def test_file_declaration_refuses_an_opposite_native_case(project):
    config = project / 'pyproject.toml'
    config.write_text(config.read_text(encoding='utf-8').replace(
        '[tool.test_graph.plugins.python]\n',
        '[tool.test_graph.plugins.python]\nhost_marker = "native"\n'), encoding='utf-8')
    (project / TARGET).write_text(
        '# Test host: posix\nimport pytest\n'
        '@pytest.mark.native("nt", variants=("one",))\n'
        'def test_it(): pass\n', encoding='utf-8')
    _commit_fixture(project, 'pyproject.toml', TARGET)
    _, err = _invoke(project, 'run', '--preview', '--files', TARGET, status=2)
    assert TARGET in err
