"""Ordinary graph runs decide what may launch and what can be saved.

Guards:
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.config.settings_hash
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.run.log_run
- dev.tools._test_graph.core.status.board_report
- dev.tools._test_graph.core.status.render_board
- dev.tools._test_graph.core.status.status_command
- dev.tools._test_graph.core.select.select_tests
- dev.tools._test_graph.core.select.failure_spread
- dev.tools._test_graph.core.select.replay
- dev.tools._test_graph.languages.python.plugin.pytest_runtest_logreport
- dev.tools._test_graph.languages.python.plugin.pytest_sessionfinish
- dev.tools._test_graph.languages.python.runner.fold_results
- dev.tools._test_graph.languages.python.runner.progress_evidence
- dev.tools._test_graph.languages.python.runner.progress_check
"""

import io
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.tools._intent import identity
from dev.tools._test_graph.core import config, environment, formats, run, status, store, trees
from dev.tools._test_graph.languages.python import plugin
from tests._graph_fixture import CANARY, NEIGHBOR, TARGET, _commit_fixture, _fail, _git, _invoke, launches, project
from tests._repo_root import repository_root


COMPONENT = "src/fixture/component.py"
SOURCE = 'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n'


def _files(root):
    settings = config.load_config(root / "dev/tools")
    board = store.read_board(store.find_store(root), config=settings)
    return status.board_report(board, *trees.read_worktree(root, settings), config=settings)["files"]


def test_named_pass_reuse_logs_failures_and_distinguishes_missing_results(project, launches, monkeypatch):
    failure = "tests/test_failure.py"
    # Keep every import readable here. The generated canary imports by variable name.
    (project / CANARY).write_bytes(b"def test_it():\n    import fixture\n    assert fixture\n")
    (project / failure).write_bytes(b"def test_it():\n    assert False\n")
    (project / COMPONENT).write_text(SOURCE, encoding="utf-8")
    body = f'"""Guards:\n- {COMPONENT}\n"""\nfrom fixture.component import result\ndef test_it():\n    assert result() == 1\n'
    (project / TARGET).write_text(body, encoding="utf-8")
    _commit_fixture(project, "src", "tests")
    monkeypatch.syspath_prepend(str(repository_root(Path(__file__)) / "dev/tools"))
    for name in ("CODEX_THREAD_ID", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_AGENT_ID",
                 "ANTIGRAVITY_CONVERSATION_ID"):
        monkeypatch.delenv(name, raising=False)

    first, _ = _invoke(project, "run", "--files", CANARY, TARGET)
    assert "canary" in first and "selected as stale" in first and "all green" in first
    assert "reused: 0" in first
    assert any(failure in line and "stale file(s) outside this run" in line for line in first.splitlines())
    _invoke(project, "run", "--files", TARGET)
    assert launches == [[CANARY], [TARGET]]

    run_id = "cairn-port-fixture"
    monkeypatch.setenv("CODEX_THREAD_ID", run_id)
    _fail(monkeypatch, failure)
    second, _ = _invoke(project, "run", "--files", CANARY, TARGET, failure, status=1)
    assert "not green" in second and "reused: 2" in second
    assert launches == [[CANARY], [TARGET], [failure]]
    log = store.find_store(project) / "runs.jsonl"
    passed, failed = map(json.loads, log.read_text(encoding="utf-8").splitlines())
    assert passed["status"] == 0 and passed["run"] is None
    assert failed["status"] == 1 and failed["files"] == 1 and failed["names"] == [failure]
    assert failed["end"] >= failed["start"] and failed["seconds"] == 0.25
    assert failed["run"] == identity.stage_fingerprint(provider="codex", kind="thread", raw=run_id)
    report, _ = _invoke(project, "status", status=1)
    listing, _, verdict = report.partition("\nstatus: ")
    assert "test_failure.py: failed" in listing and "test_neighbor.py: stale" in listing
    assert "partial tests: 0" in verdict.splitlines() and TARGET not in verdict
    assert any(failure in line and "failed" in line for line in verdict.splitlines())
    assert any(NEIGHBOR in line and "no record" in line for line in verdict.splitlines())

    (project / COMPONENT).write_bytes(b"def result():\n    return 2\n")
    assert TARGET in _invoke(project, "select")[0].splitlines()
    (project / COMPONENT).write_text(SOURCE.replace("one", "two").replace("return 1", "return 2"), encoding="utf-8")
    (project / TARGET).write_text(body.replace("== 1", "== 2"), encoding="utf-8")
    _commit_fixture(project, COMPONENT, TARGET)
    revisions = project / "commits"
    revisions.write_bytes(b"HEAD\n")
    assert f"selected {TARGET}" in _invoke(project, "replay", "--commits", str(revisions))[0]


def test_only_result_settings_require_new_admission(project, launches):
    settings = project / "pyproject.toml"
    _invoke(project, "run", "--files", CANARY)
    before = config.read_pyproject(project)["tool"]["test_graph"]
    text = settings.read_text(encoding="utf-8").replace(
        "root_files = []", 'root_files = ["AGENTS.md"]\nunread_files = ["dev/NOTES.md"]')
    settings.write_text(text, encoding="utf-8")
    _commit_fixture(project, "pyproject.toml")
    table = config.read_pyproject(project)["tool"]["test_graph"]
    assert before != table and config.settings_hash(before) == config.settings_hash(table)
    _invoke(project, "run", "--files", TARGET)
    assert launches == [[CANARY], [TARGET]]
    table["plugins"]["python"]["pytest_config"] = "pytest.toml"
    assert config.settings_hash(before) != config.settings_hash(table)
    settings.write_text(text.replace('skip_marker = ""', 'skip_marker = "slow"'), encoding="utf-8")
    _, err = _invoke(project, "run", "--files", NEIGHBOR, status=3)
    assert "graph settings" in err and "--new-environment" in err
    assert launches == [[CANARY], [TARGET]]


def test_invalid_inputs_and_unaccepted_canaries_stop_before_targets(project, launches, monkeypatch):
    folder = store.find_store(project)
    untracked = "tests/test_untracked.py"
    (project / untracked).write_bytes((project / TARGET).read_bytes())
    _invoke(project, "run", "--files", TARGET, untracked, status=4)
    _invoke(project, "run", "--files", TARGET, TARGET, status=4)
    (project / untracked).unlink()
    original = (project / TARGET).read_bytes()
    (project / TARGET).write_bytes(original.replace(b"pass", b"assert False"))
    _, err = _invoke(project, "run", "--files", CANARY, TARGET, status=4)
    assert "commit the test inputs" in err
    (project / TARGET).write_bytes(original)
    _git(project, "rm", "--cached", "--", CANARY)
    _invoke(project, "run", "--files", TARGET, status=4)
    assert not launches and not folder.exists()

    _git(project, "add", "--", CANARY)
    with monkeypatch.context() as patch:
        _fail(patch, CANARY)
        _invoke(project, "run", "--files", CANARY, TARGET, status=4)
    assert launches == [[CANARY]] and not folder.exists()

    launch = run.launch_plugin

    def untrack(backend, checkout, *args, **kwargs):
        _git(checkout, "rm", "--cached", "--", TARGET)
        return launch(backend, checkout, *args, **kwargs)

    monkeypatch.setattr(run, "launch_plugin", untrack)
    _invoke(project, "run", "--files", CANARY, TARGET, status=4)
    assert launches == [[CANARY], [CANARY]] and (project / TARGET).is_file()
    assert not folder.exists()


def test_expected_failure_saves_the_reason_instead_of_the_traceback(project, launches, monkeypatch):
    _invoke(project, "run", "--files", CANARY)
    # Isolate the fixture's plugin session from the enclosing test run.
    with monkeypatch.context() as patch:
        patch.setattr(plugin, "_ACTIVE", {})
        result = project / "report.json"
        options = {"graph_results": str(result), "graph_code_roots": [], "graph_watched_distributions": []}
        session = SimpleNamespace(config=SimpleNamespace(getoption=options.get, option=SimpleNamespace(markexpr="")))
        plugin.pytest_configure(session.config)
        passed, known = TARGET + "::test_it", TARGET + "::test_known"
        session.items = [SimpleNamespace(nodeid=node) for node in (passed, known)]
        plugin.pytest_collection_finish(session)
        for node in (passed, known):
            for phase in ("setup", "call", "teardown"):
                skipped = node == known and phase == "call"
                report = SimpleNamespace(nodeid=node, when=phase, passed=not skipped, skipped=skipped, failed=False)
                if skipped:
                    report.wasxfail = "known gap"
                    report.longrepr = "AssertionError: line one\nline two"
                plugin.pytest_runtest_logreport(report)
        plugin.pytest_sessionfinish(session)
    observed = json.loads(result.read_bytes())
    launch = run.launch_plugin

    def expected(*args, **kwargs):
        code, raw = launch(*args, **kwargs)
        return code, raw | {key: observed[key] for key in ("collected", "outcomes", "skipDetails")}

    monkeypatch.setattr(run, "launch_plugin", expected)
    _invoke(project, "run", "--files", TARGET)
    saved = _files(project)[TARGET]
    assert saved["state"] == "green"
    detail = saved["record"]["skips"][known]
    assert detail["outcome"] == "xfailed" and detail["reason"] == "known gap"


def test_progress_requires_admission_and_unchanged_checkout_and_yields_to_failure(project, launches, monkeypatch):
    graph = store.find_store(project) / store.GRAPH_NAME
    launch = run.launch_plugin

    def interrupted(backend, checkout, paths, *args, **kwargs):
        code, raw = launch(backend, checkout, paths, *args, **kwargs)
        assert kwargs["progress"] is None
        return (4, None) if TARGET in paths else (code, raw)

    with monkeypatch.context() as patch:
        patch.setattr(run, "launch_plugin", interrupted)
        _invoke(project, "run", "--files", CANARY, TARGET, NEIGHBOR, status=4)
    assert launches == [[CANARY], [NEIGHBOR, TARGET]] and not graph.exists()
    _invoke(project, "run", "--files", CANARY)

    def finish(backend, checkout, paths, *args, **kwargs):
        _, raw = launch(backend, checkout, paths, *args, **kwargs)
        header = dict(raw, kind="header", environment={"environment": raw["environment"]})
        node = TARGET + "::test_it"
        line = {"kind": "file", "path": TARGET, "collected": [node], "errors": False,
                "outcomes": {node: "passed"}, "seconds": {node: 0.25}}
        if changed:
            (checkout / "src/fixture/__init__.py").write_bytes(b"changed = True\n")
        (checkout / formats.PROGRESS_NAME).write_text(
            json.dumps(header) + "\n" + json.dumps(line) + "\n", encoding="utf-8")
        kwargs["progress"](checkout)
        if changed:
            return 4, None
        assert _files(project)[TARGET]["state"] == "green"
        raw["outcomes"][node] = "error"
        return 1, raw

    monkeypatch.setattr(run, "launch_plugin", finish)
    changed = True
    _, err = _invoke(project, "run", "--files", TARGET, NEIGHBOR, status=4)
    assert "per-file saving stopped: the worktree changed during the run" in err
    assert _files(project)[TARGET]["state"] == "stale"
    changed = False
    _invoke(project, "run", "--files", TARGET, status=1)
    assert _files(project)[TARGET]["state"] == "failed"


def test_named_resume_checks_scope_and_generation_before_publication(project, launches, monkeypatch):
    names = sorted([CANARY, TARGET, NEIGHBOR])
    (project / COMPONENT).write_text(SOURCE, encoding="utf-8")
    (project / "src/fixture/caller.py").write_bytes(
        b"from fixture.component import result\n\ndef other():\n    return result()\n")
    for path in (CANARY, NEIGHBOR):
        (project / path).write_bytes(
            b'"""Guards:\n- fixture.caller.other\n"""\nfrom fixture.caller import other\ndef test_it():\n    assert other()\n')
    settings = project / "pyproject.toml"
    settings.write_text(settings.read_text(encoding="utf-8").replace(
        "broad_folders = []", "broad_folders = []\nroutine_run_file_threshold = 1"), encoding="utf-8")
    _commit_fixture(project, "src", "tests", "pyproject.toml")
    approved = ("--maintainer-approved", "3", "--files", *names)
    _invoke(project, "run", *approved)
    (project / TARGET).write_bytes(
        b'"""Guards:\n- fixture.component.result\n"""\nfrom fixture.component import result\ndef test_it():\n    assert result() == 2\n')
    _commit_fixture(project, TARGET)
    _fail(monkeypatch, TARGET)
    launches.clear()
    _, err = _invoke(project, "run", "--files", *names, status=4)
    assert "resume with --resume --maintainer-approved 3 and the original --files list" in err
    folder = store.find_store(project)
    recipe = folder / f"pending-{sys.platform}.json"
    _invoke(project, "run", "--resume", "--files", TARGET, NEIGHBOR, status=4)
    saved = recipe.read_bytes()
    unsigned = json.loads(saved)
    del unsigned["id"]
    token = unsigned.pop("generation")
    wrong = ("b" if token[0] != "b" else "a") + token[1:]
    for invalid in (unsigned, dict(unsigned, generation=wrong)):
        recipe.write_text(json.dumps(dict(invalid, id=environment.binding(invalid))), encoding="utf-8")
        _, err = _invoke(project, "run", "--resume", *approved, status=4)
        assert "saved recipe" in err
    recipe.write_bytes(saved)
    _invoke(project, "run", "--resume", "--files", *names, status=4)
    assert launches == [[TARGET]]

    replace = os.replace
    graph = folder / store.GRAPH_NAME

    def publish(source, destination):
        if Path(destination) == graph:
            assert not recipe.exists()
        return replace(source, destination)

    monkeypatch.setattr(os, "replace", publish)
    _invoke(project, "run", "--resume", *approved)
    assert launches == [[TARGET], [CANARY, NEIGHBOR]]
    assert not recipe.exists()
    board = json.loads(graph.read_bytes())
    assert board["format"] == store.FORMAT and "pending" not in board


@pytest.mark.parametrize("edit, due", [
    ("revert", set()),
    ("data", {TARGET}),
    ("test", {TARGET}),
    ("implementation", set()),
    ("environment", {TARGET, NEIGHBOR}),
])
def test_only_applicable_private_checkout_passes_survive(project, launches, monkeypatch, edit, due):
    source = "docs/input.txt"
    (project / "docs").mkdir()
    (project / source).write_bytes(b"before")
    settings = project / "pyproject.toml"
    settings.write_text(settings.read_text(encoding="utf-8").replace(
        "roots = [", 'roots = [\n    {path = "docs", kind = "plain"},', 1), encoding="utf-8")
    (project / COMPONENT).write_text(SOURCE, encoding="utf-8")
    body = ('"""Guards:\n- docs/input.txt\n"""\nfrom pathlib import Path\n'
            'def test_it():\n    assert Path("docs/input.txt").read_text() == "before"\n')
    (project / TARGET).write_text(body, encoding="utf-8")
    (project / NEIGHBOR).write_bytes(b"from fixture.component import result\ndef test_it():\n    assert result() == 1\n")
    _commit_fixture(project, "src", "docs", "tests", "pyproject.toml")
    _invoke(project, "run", "--files", CANARY)
    launch = run.launch_plugin
    acquired = []

    def edit_caller(backend, checkout, paths, *args, **kwargs):
        acquired.append(checkout)
        assert checkout not in (caller, project)
        assert store.find_store(checkout) == store.find_store(caller)
        if edit in ("revert", "data"):
            (caller / source).write_bytes(b"during")
        elif edit == "test":
            (caller / TARGET).write_text(body.replace("before", "after"), encoding="utf-8")
        elif edit == "implementation":
            (caller / COMPONENT).write_text(SOURCE.replace("return 1", "return int('1')"), encoding="utf-8")
        else:
            (caller / "environment.yml").write_bytes(b"dependencies:\n  - example\n")
        assert (checkout / source).read_bytes() == b"before"
        observed = launch(backend, checkout, paths, *args, **kwargs)
        if edit == "revert":
            (caller / source).write_bytes(b"before")
        return observed

    monkeypatch.setattr(run, "launch_plugin", edit_caller)
    caller = project.with_name(project.name + "-editing")
    _git(project, "worktree", "add", "--detach", str(caller), "HEAD")
    try:
        err = io.StringIO()
        result = run.run_ordinary(caller, False, None, io.StringIO(), err,
                                  config=config.load_config(caller / "dev/tools"), named=[TARGET, NEIGHBOR])
        assert result == (4 if edit == "environment" else 0), err.getvalue()
        assert launches == [[CANARY], [NEIGHBOR, TARGET]]
        assert len(acquired) == 1 and not acquired[0].exists()
        confirm = ["--new-environment"] if edit == "environment" else []
        preview, _ = _invoke(caller, "run", "--preview", *confirm, "--files", TARGET, NEIGHBOR)
        assert {path for path in (TARGET, NEIGHBOR) if path in preview} == due, preview
        files = _files(caller)
        assert {path for path in (TARGET, NEIGHBOR) if files[path]["state"] == "green"} == {TARGET, NEIGHBOR} - due
    finally:
        _git(project, "worktree", "remove", "--force", str(caller))


def test_unreadable_whole_file_guard_withholds_only_its_pass(project, launches):
    refused = "src/fixture/refused.py"
    (project / refused).write_bytes(b"\0unreadable")
    (project / TARGET).write_text(f'"""Guards:\n- {refused}\n"""\ndef test_it():\n    pass\n', encoding="utf-8")
    _commit_fixture(project, refused, TARGET)
    _invoke(project, "run", "--files", CANARY)
    _, err = _invoke(project, "run", "--files", TARGET, NEIGHBOR)
    assert launches == [[CANARY], [NEIGHBOR, TARGET]]
    assert f"pass withheld for an unverified promise: {TARGET}" in err
    board = store.read_board(store.find_store(project), config=config.load_config(project / "dev/tools"))
    assert "pass" not in board["files"].get(TARGET, {}) and board["files"][NEIGHBOR]["pass"]
