"""Saved graph results, runner evidence, and the rules that admit them.

Guards:
- dev.tools._test_graph.core.store.read_board
- dev.tools._test_graph.core.store.find_store
- dev.tools._test_graph.core.store._writer_lock
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.run._save_run
- dev.tools._test_graph.core.run.run_command
- dev.tools._test_graph.core.store.write_board
- dev.tools._test_graph.core.status.board_report
- dev.tools._test_graph.core.store.merge_run
- dev.tools._test_graph.core.status.read_accepted
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.status.green
- dev.tools._test_graph.core.store.save_run_results
- dev.tools._test_graph.core.release.Candidate.accepts_skip
- dev.tools._test_graph.core.release.native_roster_problems
- dev.tools._test_graph.core.release.platform_files
- dev.tools._test_graph.core.release.native_host
- dev.tools._test_graph.languages.python.environment.check_observation
- dev.tools._test_graph.languages.python.plugin.file_service
- dev.tools._test_graph.core.paths.file_service
- dev.tools._test_graph.languages.python.runner.start_pytest
- dev.tools._test_graph.languages.python.runner.fold_results
- dev.tools._test_graph.languages.interpreted.interface
- dev/tools/_test_graph/languages/matlab/runner.py::_shape
- dev/tools/_test_graph/languages/matlab/runner.py::_rows
- dev.tools._test_graph.core.store.read_json
- dev.tools._test_graph.core.store._convert_format
- dev.tools._test_graph.core.store.convert_saved_graph
- dev.tools._test_graph.core.environment.canary_parts
- dev.tools._test_graph.core.run.test_paths
- dev.tools._test_graph.languages.python.runner.execution_environment
- dev.tools._test_graph.core.status.project
- dev.tools._test_graph.languages.python.runner.launch_pytest
- dev.tools._test_graph.languages.python.environment.measure
- dev.tools._test_graph.languages.python.environment.measure_roots
- dev.tools._test_graph.languages.python.environment.observe
- dev.tools._test_graph.languages.python.environment.identity
- dev.tools._test_graph.core.status.status_command
- dev.tools._test_graph.core.status._board_file_reason
- dev.tools._test_graph.languages.python.marks.excluded_on_platform
- dev.tools._test_graph.languages.python.marks.platform_companions
- dev.tools._test_graph.core.run._prepare_run
- dev.tools._test_graph.core.environment.is_listed
- dev.tools._test_graph.core.environment.owner_marks
- dev.tools._test_graph.core.environment.canary_files
- dev.tools._test_graph.core.environment.runner_identity_key
- dev.tools._test_graph.core.environment.marking_canary_files
- dev.tools._test_graph.core.environment.fingerprint_programs
- dev.tools._test_graph.core.environment.scope_plugins
- dev.tools._test_graph.core.status.with_skip_mark_leftout
- dev.tools._test_graph.core.status.observation_backend
- dev.tools._test_graph.core.status.observation_matches
- dev.tools._test_graph.core.status.print_unguarded
- dev.tools._test_graph.core.status.print_misses
- dev.tools._test_graph.core.status.environment_scope
- dev.tools._test_graph.core.store.is_plain
- dev.tools._test_graph.core.store.store_is_plain
- dev.tools._test_graph.core.store.valid_path
- dev.tools._test_graph.core.store.board_refusal
- dev.tools._test_graph.core.store.empty_board
- dev.tools._test_graph.core.store.StoredBoardError
- dev.tools._test_graph.core.store.read_store_file
- dev.tools._test_graph.core.store.translate_stored_graph
- dev.tools._test_graph.core.store.expand_board
- dev.tools._test_graph.core.environment.with_rechecked_identities
- dev.tools._test_graph.core.status.is_admitted
- dev.tools._test_graph.core.run._runner_files_committed
- dev.tools._test_graph.core.run._stop_message
- dev.tools._test_graph.core.run._approval_count
- dev.tools._test_graph.core.environment.core_binding
- dev.tools._test_graph.core.environment.environment_fingerprint
- dev.tools._test_graph.languages.python.runner.identity

"""

import io
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from dev.tools._test_graph.core import cli, store as runner
from dev.tools._test_graph.core import config as graph_config, environment as graph_environment, keys as graph_keys, paths as graph_paths, run, status, trees
from dev.tools._test_graph.languages import runner_for
from dev.tools._test_graph.languages.python import environment, plugin, runner as python_runner
from tests._graph_fixture import CANARY, NEIGHBOR, TARGET, _commit_fixture, _fail, _git, _invoke, _record_passes, launches, project
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
MISSING = "tests/test_missing.py"


@pytest.fixture
def store(tmp_path):
    folder = tmp_path / "test-graph"
    folder.mkdir()
    return folder, graph_config.load_config(ROOT / "dev/tools")


def _result(key):
    return {"key": key, "commit": "a" * 40, "seq": 1, "skipped": 0,
            "seconds": 0.1, "worktree": "fixture"}


def test_keeps_complete_result_keys_and_saved_skips(store):
    folder, config = store
    shared = {"file:dev/module.py": "shared digest"}
    first = {**shared, "test:" + TARGET: "first digest"}
    second = {**shared, "test:" + NEIGHBOR: "second digest"}
    skips = {NEIGHBOR + "::test_other": {"outcome": "skipped", "phase": "setup", "reason": "requires native nt test host",
                                         "source": {"kind": "mark"}}}
    files = {TARGET: {"pass": [_result(first)]},
             NEIGHBOR: {"pass": [{**_result(second), "skipped": 1, "skips": skips}]}}

    def change(board):
        board.update(seq=1, files=files)

    assert runner.write_board(folder, change, config=config)
    saved = json.loads((folder / runner.GRAPH_NAME).read_bytes())
    pairs = set(first.items()) | set(second.items())
    assert {tuple(pair) for pair in saved["keyTable"]} == pairs
    assert len(saved["keyTable"]) == len(pairs)
    reopened = runner.read_board(folder, config=config)
    assert reopened["files"] == files

    def unnamed(board):
        board["files"][NEIGHBOR]["pass"][0]["skips"] = {}

    assert not runner.write_board(folder, unnamed, io.StringIO(), config=config)
    assert runner.read_board(folder, config=config)["files"] == files


@pytest.mark.parametrize("version", [11, 12])
def test_format_11_graph_converts_on_write_and_keeps_its_results(store, version):
    folder, config = store
    key = {"file:dev/module.py": "shared digest", "test:" + TARGET: "digest"}
    kept = {TARGET: {"pass": [_result(key)]}}
    files = {**kept, NEIGHBOR: {"pass": [{**_result({"test:" + NEIGHBOR: "digest"}), "skipped": 1}]}}
    old = runner.empty_board() | {"seq": 1, "files": files}
    if version == 12:
        old = runner._compact_board(old) | {"certification": {TARGET: {"key": [0]}}}
    else:
        old["certification"] = {TARGET: {"key": key}}
    path = folder / runner.GRAPH_NAME
    raw = json.dumps(old | {"format": version}).encode()
    path.write_bytes(raw)
    err = io.StringIO()
    assert runner.write_board(folder, lambda board: None, err, config=config)
    backup = folder / f"graph-{sys.platform}.format-{version}.json"
    assert backup.read_bytes() == raw
    assert backup.name in err.getvalue()
    saved = json.loads(path.read_bytes())
    assert saved["format"] == runner.FORMAT and "keyTable" in saved and "certification" not in saved
    reopened = runner.read_board(folder, config=config)
    assert reopened["seq"] == 1
    assert reopened["files"] == kept  # a result that counts skips without naming them is dropped


def _stub_bytes(runner):
    return json.dumps({"format": 99, "movedTo": runner.GRAPH_NAME}).encode()


def test_earlier_results_stay_in_place_and_an_exact_pointer_allows_rebuilding(store):
    folder, config = store
    target = folder / runner.GRAPH_NAME
    earlier_name = folder / f"board-{sys.platform}.json"
    earlier_folder = folder.parent / "promise-board-4"
    earlier_folder.mkdir()
    earlier_path = earlier_folder / runner.GRAPH_NAME
    old = json.dumps(runner.empty_board() | {"format": 11, "seq": 1}).encode()
    set_aside = folder.parent / "saved-graph.json"
    target.write_bytes(b'{"format": 3}')
    err = io.StringIO()
    assert not runner.write_board(folder, lambda board: None, err, config=config)
    assert "rebuild" in err.getvalue()
    target.unlink()
    for path in (earlier_name, earlier_path):
        path.write_bytes(old)
        err = io.StringIO()
        assert not runner.write_board(folder, lambda board: board.update(seq=2), err, config=config)
        assert "set it aside and rebuild" in err.getvalue()
        assert runner.read_board(folder, config=config)["seq"] == 0
        assert path.read_bytes() == old
        path.rename(set_aside.with_name(f"saved-{path.parent.name}-{path.name}"))

    stub = _stub_bytes(runner)
    earlier_name.write_bytes(stub)
    legacy_blob = folder / "blobs" / ("a" * 40)
    legacy_blob.parent.mkdir()
    legacy_blob.write_bytes(b"earlier snapshot")
    assert runner.write_board(folder, lambda board: board.update(seq=1), config=config)
    assert runner.read_board(folder, config=config)["seq"] == 1
    assert earlier_name.read_bytes() == stub
    assert legacy_blob.read_bytes() == b"earlier snapshot"


@pytest.mark.parametrize("limit", ["candidate-bytes", "existing-bytes", "key-references"])
def test_write_refuses_over_limit_evidence_before_preparing_a_replacement(store, monkeypatch, limit):
    folder, config = store
    ref = {"test:" + TARGET: "digest"}
    assert runner.write_board(folder, lambda board: None, config=config)
    path = folder / runner.GRAPH_NAME
    original = path.read_bytes()
    if limit == "existing-bytes":
        monkeypatch.setattr(runner, "BOARD_LIMIT", len(original) - 1)
    elif limit == "candidate-bytes":
        monkeypatch.setattr(runner, "BOARD_LIMIT", len(original))
    else:
        monkeypatch.setattr(runner, "_MAX_KEY_REFERENCES", 0)

    def change(board):
        board.update(seq=1, files={TARGET: {"pass": [_result(ref)]}})

    err = io.StringIO()
    assert not runner.write_board(folder, change, err, config=config,
                                  prepare=lambda: pytest.fail("refused graph reached prepare"))
    assert "read limit" in err.getvalue() or "key references" in err.getvalue()
    assert path.read_bytes() == original


def test_read_accepts_translated_keys_and_refuses_malformed_references(store):
    folder, config = store
    path = folder / runner.GRAPH_NAME
    key = {"test:" + TARGET: "digest"}
    result = {"key": [0], "commit": "", "seq": 1, "skipped": 0, "seconds": 0, "worktree": "old"}
    translated = {"format": runner.FORMAT, "seq": 1, "generation": "a" * 32,
                  "fingerprints": [], "keyTable": [list(item) for item in key.items()],
                  "files": {TARGET: {"pass": [result]}}}
    path.write_text(json.dumps(translated), encoding="utf-8")
    board = runner.read_board(folder, config=config)
    assert board["files"][TARGET]["pass"][0]["key"] == key

    translated["keyTable"].append(["test:" + TARGET, "other digest"])
    for invalid in ([0, 1], [True], [2]):
        result["key"] = invalid
        path.write_text(json.dumps(translated), encoding="utf-8")
        assert runner.read_board(folder, config=config)["seq"] == 0


def test_a_rebuilt_or_newer_graph_cannot_be_overwritten_during_a_run(project, launches, monkeypatch):
    _accept_with(project)
    config = graph_config.load_config(project / "dev/tools")
    folder = runner.find_store(project)
    path = folder / runner.GRAPH_NAME
    blobs = folder / "blobs"
    blobs.mkdir()
    retained = blobs / ("1" * 40)
    retained.write_bytes(b"retain")
    original = path.read_bytes()
    rebuilt = json.loads(original)
    assert rebuilt["seq"] > 0 and rebuilt["generation"]
    rebuilt.update(generation="f" * 32, seq=rebuilt["seq"] + 5)
    newer = json.dumps({"format": 1000}).encode()
    path.write_bytes(newer)
    code, _, message = _preview(project, "--files", TARGET)
    assert code == 4 and "newer" in message
    assert run.run_ordinary(project, False, None, io.StringIO(), io.StringIO(), config=config, named=[TARGET]) == 4
    assert not launches and path.read_bytes() == newer
    assert list(blobs.iterdir()) == [retained] and retained.read_bytes() == b"retain"

    launch = run.launch_plugin

    def replace_during_run(backend, checkout, *args, **kwargs):
        assert runner.find_store(checkout) == folder
        result = launch(backend, checkout, *args, **kwargs)
        path.write_bytes(replacement)
        return result

    monkeypatch.setattr(run, "launch_plugin", replace_during_run)
    for replacement, reason in ((json.dumps(rebuilt).encode(), "replaced"), (newer, "newer")):
        path.write_bytes(original)
        launches.clear()
        err = io.StringIO()
        assert run.run_ordinary(project, False, None, io.StringIO(), err, config=config, named=[TARGET]) == 4
        assert launches == [[TARGET]] and reason in err.getvalue()
        assert path.read_bytes() == replacement
        assert list(blobs.iterdir()) == [retained] and retained.read_bytes() == b"retain"


def test_unnamed_pass_cannot_displace_a_newer_failure(project, launches, monkeypatch):
    _accept_with(project)
    folder, config = _record_passes(project, TARGET)
    tree, ids = trees.read_worktree(project, config)
    keys = graph_keys.result_keys(tree, ids, config)
    skipped = {"outcome": "skip", "skipped": 1, "seconds": 0}
    others = (NEIGHBOR, CANARY)
    assert runner.write_board(folder, lambda board: runner.merge_run(
        board, keys, "", dict.fromkeys(others, skipped), "fixture"), config=config)
    launch = run.launch_plugin

    def fail_elsewhere(*args, **kwargs):
        result = launch(*args, **kwargs)
        failure = {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0}}
        assert runner.write_board(folder, lambda board: runner.merge_run(
            board, keys, "", failure, "other writer"), config=config)
        return result

    monkeypatch.setattr(run, "launch_plugin", fail_elsewhere)
    err = io.StringIO()
    assert run.run_ordinary(project, False, None, io.StringIO(), err, spot=1, seed=1, config=config) == 0, err.getvalue()
    assert launches == [[TARGET]]
    assert "test_target.py: failed" in _command(project, "status", status=1)


def test_release_merge_failure_keeps_previous_evidence(project, launches, monkeypatch):
    from types import SimpleNamespace

    folder = runner.find_store(project, create=True)
    config = graph_config.load_config(project / "dev/tools")
    blobs = folder / "blobs"
    blobs.mkdir()
    kept = blobs / ("1" * 40)
    kept.write_bytes(b"retain")

    def refuse(*args, **kwargs):
        raise ValueError("simulated merge failure")

    monkeypatch.setattr(runner, "merge_run", refuse)
    files = frozenset({CANARY, TARGET})
    candidate = SimpleNamespace(identities={}, verify=lambda: None, origin=lambda fingerprint: "fixture",
                                host="mac", files=files, batch_limit=10)
    with pytest.raises(ValueError, match="simulated merge failure"):
        run.run_command(project, io.StringIO(), io.StringIO(), config=config, named=sorted(files), candidate=candidate)
    assert TARGET in launches[-1]
    assert not (folder / runner.GRAPH_NAME).exists()
    assert list(blobs.iterdir()) == [kept] and kept.read_bytes() == b"retain"


def test_failed_writes_leave_existing_evidence_intact(store, monkeypatch):
    folder, config = store
    blobs = folder / "blobs"
    blobs.mkdir()
    kept = blobs / ("1" * 40)
    kept.write_bytes(b"retain")
    path = folder / runner.GRAPH_NAME

    def change(board):
        raise ValueError("simulated change failure")

    def prepare():
        raise RuntimeError("simulated prepare failure")

    with pytest.raises(ValueError, match="simulated change failure"):
        runner.write_board(folder, change, config=config)
    assert not path.exists()
    with pytest.raises(RuntimeError, match="simulated prepare failure"):
        runner.write_board(folder, lambda board: None, config=config, prepare=prepare)
    assert not path.exists()
    replace = os.replace

    def refuse(source, destination):
        if Path(destination) == path:
            raise OSError("simulated replace refusal")
        replace(source, destination)

    monkeypatch.setattr(os, "replace", refuse)
    err = io.StringIO()
    assert not runner.write_board(folder, lambda board: None, err, config=config)
    assert "nothing recorded" in err.getvalue() and not path.exists()
    assert list(blobs.iterdir()) == [kept] and kept.read_bytes() == b"retain"


def _blob_of(raw):
    digest = trees.blob_digest(len(raw))
    digest.update(raw)
    return digest.hexdigest()


def _put_blob(blobs, raw):
    """Store ``raw`` as its blob file, the way a graph run leaves it; return the id."""
    blobId = _blob_of(raw)
    (blobs / blobId).write_bytes(raw)
    return blobId


def _hold_lock(path):
    """Lock ``path`` the way the graph does, from a second handle; return it (close it to release)."""
    fd = os.open(path, os.O_RDWR)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fd


@pytest.mark.parametrize("held", [b"", b"held"], ids=["empty", "bytes"])
def test_a_leftover_writer_lock_does_not_block_a_write_and_stays(store, held):
    folder, config = store
    lock = folder / "writer.lock"
    lock.write_bytes(held)
    assert runner.write_board(folder, lambda board: None, io.StringIO(), config=config)
    assert (folder / runner.GRAPH_NAME).is_file()
    assert lock.read_bytes() == held
    assert runner.write_board(folder, lambda board: None, io.StringIO(), config=config)
    assert lock.read_bytes() == held


def test_a_writer_that_cannot_lock_in_time_records_nothing(store, monkeypatch):
    folder, config = store
    blobs = folder / "blobs"
    blobs.mkdir()
    (blobs / ("1" * 40)).write_bytes(b"retain")
    lock = folder / "writer.lock"
    lock.write_bytes(b"held")
    new = b"new = 1\n"

    def prepare():
        _put_blob(blobs, new)

    monkeypatch.setattr(runner, "_LOCK_TIMEOUT", 0.3)
    holder = _hold_lock(lock)
    try:
        err = io.StringIO()
        assert runner.write_board(folder, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        os.close(holder)
    assert "nothing recorded" in err.getvalue()
    assert not (folder / runner.GRAPH_NAME).exists()
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]
    assert lock.read_bytes() == b"held"
    assert runner.write_board(folder, lambda board: None, io.StringIO(), config=config)


@pytest.mark.parametrize("case", ["link", "dangling-link", "folder", "fifo", "hard-link", "swap-file", "swap-link"])
def test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written(store, monkeypatch, case):
    folder, config = store
    blobs = folder / "blobs"
    blobs.mkdir()
    lock = folder / "writer.lock"
    outside = folder.parent / "outside.txt"
    outside.write_bytes(b"outside")
    new = b"new = 2\n"

    def prepare():
        _put_blob(blobs, new)

    def link(target):
        try:
            os.symlink(target, lock)
        except (OSError, NotImplementedError, AttributeError):
            pytest.skip("symbolic links are not available here")

    holder = None
    if case == "link":
        link(outside)
    elif case == "dangling-link":
        link(folder.parent / "never-made.txt")
    elif case == "folder":
        lock.mkdir()
    elif case == "fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("this host has no FIFOs (os.mkfifo)")
        os.mkfifo(lock)
    elif case == "hard-link":
        shared = folder / "shared.txt"
        shared.write_bytes(b"outside")
        try:
            os.link(shared, lock)
        except (OSError, NotImplementedError, AttributeError):
            pytest.skip("hard links to the lock file cannot be made here")
        assert os.lstat(lock).st_nlink == 2
    else:
        if os.name == "nt":
            pytest.skip("os.replace cannot move a file this test holds open on Windows")
        lock.write_bytes(b"")
        holder = _hold_lock(lock)
        monkeypatch.setattr(runner, "_LOCK_TIMEOUT", 5.0)
        swapped = []

        def swap(seconds):
            if swapped:
                return
            swapped.append(seconds)
            os.replace(lock, folder / "moved.lock")
            if case == "swap-link":
                link(outside)
            else:
                lock.write_bytes(b"")
            os.close(holder)

        monkeypatch.setattr(runner.time, "sleep", swap)
    err = io.StringIO()
    try:
        assert runner.write_board(folder, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        if holder is not None:
            try:
                os.close(holder)
            except OSError:
                pass
    assert "nothing recorded" in err.getvalue()
    assert not (folder / runner.GRAPH_NAME).exists()
    assert list((folder / "blobs").iterdir()) == []
    assert outside.read_bytes() == b"outside"
    assert not (folder.parent / "never-made.txt").exists()
    if case in ("swap-file", "swap-link"):
        assert swapped
    if case == "hard-link":
        assert lock.read_bytes() == b"outside" and (folder / "shared.txt").read_bytes() == b"outside"
    if case == "folder":
        assert lock.is_dir()
    if case in ("link", "dangling-link", "swap-link"):
        assert lock.is_symlink()
    if case == "fifo":
        assert stat.S_ISFIFO(os.lstat(lock).st_mode)


def _pass_result():
    return {"outcome": "pass", "skipped": 0, "seconds": 0}


def _fixture_key(path):
    return {path: {"test:" + path: "1" * 64}}


@pytest.mark.parametrize("scenario", ["same-board", "separate-boards", "rollback"])
def test_overlapping_writers_serialize_publication(store, monkeypatch, scenario):
    import concurrent.futures
    import threading

    folder, config = store
    blobs = folder / "blobs"
    blobs.mkdir()
    initial = "tests/unit/test_initial.py"
    previous, second = "tests/unit/test_previous.py", "tests/unit/test_second.py"
    first_board = runner.GRAPH_NAME
    other_board = "graph-other_platform.json" if scenario != "same-board" else first_board
    first_inside, second_started, second_inside, release_first = (threading.Event() for _ in range(4))

    def write(path, raw, entered=None, started=None):
        if started is not None:
            started.set()

        def change(board):
            if entered is not None:
                entered.set()
            if entered is first_inside:
                assert release_first.wait(5)
            runner.merge_run(board, _fixture_key(path), "", {path: _pass_result()}, "wt")

        def prepare():
            _put_blob(blobs, raw)

        return runner.write_board(folder, change, io.StringIO(), config=config, prepare=prepare)

    seed = b"x = 1\n"
    first = b"x = 2\n"
    last = first if scenario == "rollback" else b"x = 3\n"
    assert write(initial, seed)
    before = (folder / first_board).read_bytes()
    if scenario == "rollback":
        replace = os.replace

        def reject_first_board(source, target):
            if Path(target) == folder / first_board:
                assert (blobs / _blob_of(first)).is_file()
                raise OSError("simulated replace refusal")
            replace(source, target)

        monkeypatch.setattr(os, "replace", reject_first_board)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(write, previous, first, first_inside)
        assert first_inside.wait(5)
        monkeypatch.setattr(runner, "GRAPH_NAME", other_board)
        other = pool.submit(write, second, last, second_inside, second_started)
        try:
            assert second_started.wait(5) and not second_inside.wait(0.05)
        finally:
            release_first.set()
        assert one.result() is (scenario != "rollback")
        assert other.result()
    second_files = runner.read_board(folder, config=config)["files"]
    if scenario == "same-board":
        assert set(second_files) == {initial, previous, second}
    else:
        assert set(second_files) == {second}
        first_data = (folder / first_board).read_bytes()
        if scenario == "rollback":
            assert first_data == before
        else:
            assert set(json.loads(first_data)["files"]) == {initial, previous}
    assert {path.name for path in blobs.iterdir()} == {_blob_of(raw) for raw in (seed, first, last)}


def test_only_the_replace_being_refused_reads_as_the_graph_file_in_use(store, capsys):
    folder, config = store

    def change(board):
        board.update(seq=1, files={})

    def prepare():
        raise PermissionError("a check before the replace was refused")

    assert not runner.write_board(folder, change, config=config, prepare=prepare)
    shown = capsys.readouterr().err
    assert "PermissionError" in shown and "in use" not in shown


def _command(root, *args, status=0):
    return _invoke(root, *args, status=status)[0]


def test_a_worker_writes_its_report_through_the_file_service_and_refuses_a_missing_or_linked_tool_folder(tmp_path):
    tools = ROOT / "dev" / "tools"
    target = tmp_path / "report"
    plugin.file_service(tools).write_replacing(target, b"ready")
    assert target.read_bytes() == b"ready"
    with pytest.raises(OSError):
        plugin.file_service(tmp_path / "absent")
    linked = tmp_path / "linked-tools"
    try:
        make_symlink(linked, tools, target_is_directory=True)
    except (OSError, TypeError):
        pytest.skip("links are not available here")
    with pytest.raises(RuntimeError):
        plugin.file_service(linked)


@pytest.mark.parametrize("case, expected", [
    ("pass", "pass"),
    ("error", "fail"),
    ("incomplete", "pass"),
    ("empty", "fail"),
    ("missing", "fail"),
    ("duplicate", None),
    ("passed-and-incomplete", None),
])
def test_native_report_requires_complete_case_outcomes(case, expected):
    test_graph_matlab = runner_for("matlab")
    path = "tests/testSteady.m"
    root = Path("/fixture").absolute()
    origin = str(root / path)
    bound = {"driver": str(root / "driver.m"), "setup": str(root / "setup.m")}
    request = {
        **bound, "commit": "a" * 40, "root": str(root),
        "files": [{"path": path, "absolute": origin}],
    }
    runtime = {"matlabroot": "/runtime", "version": "26.1.0.3251617",
               "release": "R2026a", "architecture": "maca64"}
    cases = ["testSteady/first", "testSteady/second"]
    source = {
        "path": path, "origin": origin, "collected": cases,
        "outcomes": [{"name": name, "passed": True, "failed": False,
                      "incomplete": False, "duration": 0.01, "reason": "", "line": 0} for name in cases],
    }
    report = {**bound, **runtime, "protocol": 1, "commit": request["commit"], "files": [source]}

    if case == "error":
        source["outcomes"][0].update(passed=False, failed=True, incomplete=True)
    elif case == "incomplete":
        source["outcomes"][0].update(passed=False, incomplete=True)
    elif case == "empty":
        source.update(collected=[], outcomes=[])
    elif case == "missing":
        source["outcomes"].pop()
    elif case == "duplicate":
        source["outcomes"][1]["name"] = source["outcomes"][0]["name"]
    elif case == "passed-and-incomplete":
        source["outcomes"][0]["incomplete"] = True

    if expected is None:
        with pytest.raises(ValueError):
            test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
        return

    valid = test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
    rows, reason = test_graph_matlab.fold(root, [path], int(expected == "fail"), valid, config={})
    assert not reason and rows[path]["outcome"] == expected


def test_the_board_read_follows_a_linked_store_folder_but_refuses_a_linked_file(tmp_path, store):
    folder, config = store
    key = {"test:" + TARGET: "digest"}
    evidence = {TARGET: {"pass": [_result(key)]}}

    def save(board):
        board.update(seq=1, files=evidence)

    assert runner.write_board(folder, save, config=config)
    linked = tmp_path / "linked-folder"
    try:
        make_symlink(linked, folder, target_is_directory=True)
    except OSError:
        pytest.skip("this host cannot make a symbolic link")
    assert runner.read_board(linked, config=config)["files"] == evidence

    path = folder / runner.GRAPH_NAME
    saved = folder / "elsewhere.json"
    path.rename(saved)
    make_symlink(path, saved)
    raw = saved.read_bytes()
    assert not runner.read_board(folder, config=config)["files"]
    assert saved.read_bytes() == raw


def test_an_empty_board_reports_the_reason_without_disclosing_input(project):
    config = graph_config.load_config(project / "dev/tools")
    folder = runner.find_store(project, create=True)
    path = folder / runner.GRAPH_NAME
    assert runner.write_board(folder, lambda board: None, config=config)
    stored = json.loads(path.read_bytes())
    secret = "SECRET-NAME"
    cases = {
        "no graph file is stored for this host": None,
        "cannot be read": "{not json",
        "newer tool code (format 99)": json.dumps(stored | {"format": 99}),
        "fails a shape rule: the top-level keys": json.dumps(stored | {secret: 1}),
        "earlier graph": json.dumps(stored | {"format": 4}),
        "": json.dumps(stored),
    }
    for expected, text in cases.items():
        path.unlink(missing_ok=True)
        if text is not None:
            path.write_text(text, encoding="utf-8")
        report = _command(project, "status", status=3)
        assert "the graph is empty" in report
        assert secret not in report
        if expected:
            assert expected in report
        else:
            assert "no graph file" not in report and "cannot be read" not in report


def test_pytest_start_makes_its_folder_under_the_process_temp_and_removes_it(project, monkeypatch):
    private = project / "private"
    private.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(private))
    config = graph_config.load_config(project / "dev/tools")
    seen = []

    def launch(args, **kwargs):
        seen.append(Path(args[args.index("--graph-results") + 1]).parent)
        return subprocess.CompletedProcess(args, 4)

    monkeypatch.setattr(python_runner, "launch_pytest", launch)
    assert python_runner.start_pytest(project, [TARGET], config=config) == (4, None)
    assert len(seen) == 1 and seen[0].parent == private and not list(private.iterdir())


def test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence():
    config = graph_config.load_config(ROOT / "dev/tools")
    choice = "tests/test_worker.py"
    node = choice + "::test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence"
    plugin = str(ROOT / "dev/tools/_test_graph/languages/python/plugin.py")
    data = {
        "plugin": plugin, "packageFile": None, "distribution": "load",
        "workerFiles": [None, None], "workersMissing": 0,
        "workerCollections": {"gw0": [node], "gw1": [node]},
        "workerPlugins": {"gw0": plugin, "gw1": plugin},
        "codeFiles": {}, "workerCodeFiles": [{}, {}],
        "options": dict.fromkeys(("keyword", "markexpr", "deselect", "maxfail", "lf", "stepwise", "ignore", "ignore_glob")) | {"markexpr": ""},
        "collected": [node], "collectErrors": [], "collectSkips": [],
        "outcomes": {node: "passed"}, "seconds": {}, "skipDetails": {},
    }

    def fold(results, workers=2):
        return python_runner.fold_results(ROOT, [choice], 0, results, workers, "", config=config)

    folded, reason = fold(data)
    assert not reason and folded[choice]["outcome"] == "pass"
    for change in (
        {"workerPlugins": {"gw0": plugin}},
        {"workerPlugins": {"gw0": plugin, "gw1": str(ROOT / "plugin.py")}},
        {"workerCollections": {"gw0": [node], "gw1": [node + "[extra]"]}},
        {"distribution": "each"},
    ):
        assert fold(data | change)[0] is None
    assert fold(data, workers=None)[0] is None

    observation = environment.observe(config["plugins"]["python"].get("watched_distributions", []))
    measured = observation["measurement"]
    worker = {"plugin": plugin, "environment": observation}
    observed = data | {"environment": observation, "workerEnvironment": [worker, worker]}

    def fold_observed(results):
        return python_runner.fold_results(
            ROOT, [choice], 0, results, 2, "", config=config, measured=measured)

    assert fold_observed(observed)[0][choice]["outcome"] == "pass"
    assert fold_observed(data)[0] is None
    assert fold_observed(observed | {"workerEnvironment": [worker, worker | {"environment": {}}]})[0] is None


def test_a_replaced_xdist_worker_keeps_the_files_that_fully_passed():
    """A worker reports collection, is lost, and is replaced before every case reports."""
    config = graph_config.load_config(ROOT / "dev/tools")
    kept, crashed = "tests/test_kept.py", "tests/test_crashed.py"
    nodes = [kept + "::test_a", kept + "::test_b", crashed + "::test_c", crashed + "::test_d"]
    plugin = str(ROOT / "dev/tools/_test_graph/languages/python/plugin.py")
    observation = environment.observe(config["plugins"]["python"].get("watched_distributions", []))
    measured = observation["measurement"]
    worker = {"plugin": plugin, "environment": observation}
    data = {
        "plugin": plugin, "packageFile": None, "distribution": "load",
        "workerFiles": [None, None], "workersMissing": 1,
        "workerCollections": {"gw0": nodes, "gw1": nodes, "gw2": nodes},
        "workerPlugins": {"gw1": plugin, "gw2": plugin},
        "codeFiles": {}, "workerCodeFiles": [{}, {}],
        "environment": observation, "workerEnvironment": [worker, worker],
        "options": dict.fromkeys(("keyword", "markexpr", "deselect", "maxfail", "lf", "stepwise", "ignore", "ignore_glob")) | {"markexpr": ""},
        "collected": nodes, "collectErrors": [], "collectSkips": [],
        "outcomes": {nodes[0]: "passed", nodes[1]: "passed", nodes[2]: "passed"}, "seconds": {},
    }

    def fold(results, workers=2, notes=None):
        return python_runner.fold_results(ROOT, [kept, crashed], 1, results, workers, "", config=config,
                                           measured=measured, unrecorded=notes)

    notes = []
    folded, reason = fold(data, notes=notes)
    assert not reason and set(folded) == {kept} and folded[kept]["outcome"] == "pass"
    assert [path for path, _why in notes] == [crashed] and "a worker was lost" in notes[0][1]
    failing = []
    folded, reason = fold(data | {"outcomes": data["outcomes"] | {nodes[1]: "failed"}}, notes=failing)
    assert not reason and folded == {}  # a failure is not recorded, and the file is named
    assert dict(failing)[kept] == "a worker was lost and not every test reported a pass"
    erroring = []
    folded, reason = fold(data | {"collectErrors": [nodes[0]]}, notes=erroring)
    assert not reason and set(folded) == set() and dict(erroring)[kept] == "a worker was lost and it has a collect error"
    collection = "an xdist worker did not report the complete, consistent collection and origin"
    for change, expected in (
        ({"workerCollections": data["workerCollections"] | {"gw0": nodes[:2]}}, collection),  # a differing collection
        ({"workerCollections": data["workerCollections"] | {"gw3": nodes}}, collection),  # more than the lost workers
        ({"workerPlugins": {"gw1": plugin}, "workerFiles": [None], "workerCodeFiles": [{}],
          "workerEnvironment": [worker]}, collection),  # fewer finished workers than requested
        ({"distribution": "each"}, "the xdist distribution mode did not match the requested load mode"),
    ):
        assert fold(data | change) == (None, expected)
    assert fold(data, workers=None) == (None, "pytest started unrequested xdist work")


def test_a_green_survives_more_runs_than_the_old_snapshot_cap(project):
    component = project / "src/fixture/component.py"
    component.write_text("def result():\n    return 1\n", encoding="utf-8")
    (project / TARGET).write_text(
        '"""Fixture.\n\nGuards:\n- src/fixture/component.py\n"""\n\ndef test_it():\n    pass\n',
        encoding="utf-8")
    _commit_fixture(project, "src", "tests")
    folder, config = _record_passes(project, TARGET)
    tree, ids = trees.read_worktree(project, config)
    keys = graph_keys.result_keys(tree, ids, config)
    result = {NEIGHBOR: {"outcome": "pass", "skipped": 0, "seconds": 0}}
    for index in range(40):
        assert runner.write_board(folder, lambda board: runner.merge_run(
            board, keys, "", result, f"later run {index}"), config=config)
    board = runner.read_board(folder, config=config)
    report = status.board_report(board, tree, ids, config=config)
    assert report["files"][TARGET]["state"] == "green"
    assert report["files"][NEIGHBOR]["state"] == "green"
    component.write_text("def result():\n    return 3\n", encoding="utf-8")
    tree, ids = trees.read_worktree(project, config)
    assert status.board_report(board, tree, ids, config=config)["files"][TARGET]["state"] == "stale"


def test_release_skip_requires_same_case_active_condition_and_phase(tmp_path, monkeypatch):
    from dataclasses import replace

    from dev.tools._test_graph import languages
    from dev.tools._test_graph.core import release as graph_release

    path = tmp_path / TARGET
    path.parent.mkdir()
    path.write_text(
        'import os\nimport pytest\n'
        f'@pytest.mark.skipif(os.name == {os.name!r}, reason="native fixture")\n'
        'def test_active():\n    raise AssertionError\n'
        '@pytest.mark.skipif(False, reason="native fixture")\n'
        'def test_inactive():\n    raise AssertionError\n'
        'def test_dynamic():\n    if missing_tool():\n        pytest.skip("native fixture")\n',
        encoding="utf-8")
    from types import SimpleNamespace

    reader = graph_release
    policy = {'approved_skips': []}
    script = "tests/a.test.js"
    sources = {'fixture': lambda: path.read_bytes(), 'script': lambda: (
        b"import test from 'node:test';\n\n// Test host: nt\ntest('first', (t) => {\n"
        b"  t.skip('requires native nt test host');\n});\n\ntest('second', (t) => {\n  t.skip('no tool');\n});\n")}
    exact = SimpleNamespace(entries={TARGET: ('100644', 'fixture'), script: ('100644', 'script')})
    monkeypatch.setattr(trees, 'read_local_blobs', lambda root, ids: {oid: sources[oid]() for oid in ids})
    candidate = graph_release.Candidate(tmp_path, '', '', 'fixture', '', frozenset({TARGET, script}),
                                        frozenset(), {}, frozenset(), 4, exact, policy, {})
    node, reason = TARGET + '::test_active', 'native fixture'
    marker = {'kind': 'mark'}
    assert candidate.accepts_skip(node, reason, 'setup', marker)
    assert not candidate.accepts_skip(node, reason, 'setup', None)
    assert not candidate.accepts_skip(node, reason, 'call', marker)
    assert not candidate.accepts_skip(node, 'wrong reason', 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_inactive', reason, 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_dynamic', reason, 'call',
                                      {'kind': 'call', 'path': TARGET, 'line': 11})

    other = replace(candidate, marks={node: reader.NativeMark('nt', None)})
    assert other.accepts_skip(node, 'requires native nt test host', 'setup', marker)
    assert not other.accepts_skip(node, reason, 'setup', marker)
    here = replace(candidate, marks={node: reader.NativeMark('posix', None)})
    assert not here.accepts_skip(node, 'requires native nt test host', 'setup', marker)

    protected = replace(candidate, protected=frozenset({TARGET}))
    assert not protected.accepts_skip(node, reason, 'setup', marker)
    protected = replace(protected, policy={'approved_skips': [
        {'host': 'fixture', 'node': node, 'reason': reason,
         'predicates': [f'os.name == {os.name!r}']}]})
    assert protected.accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, host='other').accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, mac_required=frozenset({TARGET})).accepts_skip(node, reason, 'setup', marker)
    path.write_text(path.read_text(encoding="utf-8").replace(f'os.name == {os.name!r}', 'True'), encoding="utf-8")
    assert not protected.accepts_skip(node, reason, 'setup', marker)

    # Another language: its ``Test host:`` comment marks a case, whose own skip call confirms a call skip there.
    marks = languages.reader_for(script).file_marks(script, sources['script'](), config={})['marks']
    first, second = script + '::first', script + '::second'
    call = {'kind': 'call', 'path': script, 'line': 5}
    away = replace(candidate, marks=marks)
    assert away.accepts_skip(first, 'requires native nt test host', 'call', call)
    assert not away.accepts_skip(first, 'requires native nt test host', 'call', {**call, 'line': 9})
    assert not replace(away, host='windows').accepts_skip(first, 'requires native nt test host', 'call', call)
    tier = replace(away, protected=frozenset({script}))
    assert not tier.accepts_skip(second, 'no tool', 'call', {**call, 'line': 9})
    tier = replace(tier, policy={'approved_skips': [
        {'host': 'fixture', 'node': second, 'reason': 'no tool', 'predicates': ["t.skip('no tool')"]}]})
    assert tier.accepts_skip(second, 'no tool', 'call', {**call, 'line': 9})

    # A file's own mark leaves it out of the other platform's release files; a host of its platform must run it.
    whole = {script: reader.NativeMark('nt', None)}
    assert graph_release.platform_files({TARGET, script}, whole, 'mac') == {TARGET}
    assert graph_release.platform_files({TARGET, script}, whole, 'windows') == {TARGET, script}
    assert reader.native_host(whole, first) == 'nt'
    assert graph_release.native_roster_problems(whole, {'mac': {TARGET}, 'linux': {TARGET}, 'windows': {TARGET}})
    assert not graph_release.native_roster_problems(whole, {'mac': set(), 'linux': set(), 'windows': {script}})


_HOST = os.name


def _skip_module(*, before="", mark=f'pytest.mark.skipif(os.name == {_HOST!r}, reason="this host")', after=""):
    return ('"""Skip-mark fixture."""\nimport os\nimport pytest\n' + before + f"pytestmark = {mark}\n" + after
            + "def test_it():\n    assert True\n").encode()


def _leave_out(project, raw):
    (project / TARGET).write_bytes(raw)
    report = _command(project, "run", "--preview", "--files", TARGET, NEIGHBOR)
    return "deselected by this platform's skip mark" in report


def test_a_whole_module_os_skip_leaves_the_file_out(project):
    other = "posix" if _HOST == "nt" else "nt"
    other_mark = _skip_module(mark=f'pytest.mark.skipif(os.name == {other!r}, reason="other host")')
    companion = _skip_module(mark=f'[pytest.mark.skipif(os.name == {_HOST!r}, reason="host"), pytest.mark.slow]')
    lf, crlf = "tests/test_lf.py", "tests/test_crlf.py"
    other_host, with_companion = "tests/test_other_host.py", "tests/test_with_companion.py"
    fixtures = {lf: _skip_module(), crlf: _skip_module().replace(b"\n", b"\r\n"),
                other_host: other_mark, with_companion: companion}
    for path, raw in fixtures.items():
        (project / path).write_bytes(raw)
    _commit_fixture(project, "tests")
    report = _command(project, "run", "--preview", "--files", NEIGHBOR, *fixtures)
    assert "2 test file(s) deselected by this platform's skip mark" in report
    assert other_host in report and with_companion in report
    assert lf not in report and crlf not in report

    pyproject = project / "pyproject.toml"
    table = pyproject.read_text(encoding="utf-8").replace(
        "programs = []", 'programs = [{name = "cairn-fixture-program", marker = "slow"}]')
    pyproject.write_text(table + '\n[tool.pytest.ini_options]\nmarkers = ["slow: slow tests"]\n',
                         encoding="utf-8")
    report = _command(project, "run", "--preview", "--files", NEIGHBOR, *fixtures)
    assert "3 test file(s) deselected by this platform's skip mark" in report
    assert other_host in report and with_companion not in report


_DISPUTED = {
    "a tuple mark": {"mark": f"(pytest.mark.skipif(os.name == {_HOST!r}, reason='host'),)"},
    "a mark with no reason": {"mark": f"pytest.mark.skipif(os.name == {_HOST!r})"},
    "a companion mark outside the registered set": {
        "mark": f"[pytest.mark.skipif(os.name == {_HOST!r}, reason='host'), pytest.mark.slow]"},
    "a name rebound after the mark": {"after": "os = None\n"},
    "a statement other than an import before the mark": {"before": "HOST = 1\n"},
    "a from-import before the mark": {"before": "from os import name\n"},
    "a later import that rebinds the module": {"after": "import sys as os\n"},
    "a store into the module attribute": {"after": "os.name = 'posix'\n"},
    "sys.modules is touched": {"after": "import sys\nsys.modules['os'] = None\n"},
    "sys.modules reached through an alias": {
        "after": "import sys as s\ns.modules[__name__].pytestmark = []\n"},
    "vars() called": {"after": "vars()\n"},
    "delattr() called": {"after": "delattr(os, 'name')\n"},
    "exec() called": {"after": "exec('x = 1')\n"},
    "eval() called": {"after": "eval('1')\n"},
    "compile() called": {"after": "compile('1', '', 'eval')\n"},
    "__import__() called": {"after": "__import__('os')\n"},
    "importlib imported": {"after": "import importlib\n"},
    "builtins imported": {"after": "import builtins\n"},
    "__builtins__ read": {"after": "_ = __builtins__\n"},
    "__dict__ read": {"after": "_ = os.__dict__\n"},
    "globals() rewritten before the mark": {"before": "globals()['os'] = types.SimpleNamespace(name='nt')\n"},
    "pytestmark reset after the mark": {"after": "setattr(__import__(__name__), 'pytestmark', [])\n"},
}


def test_a_disputed_skip_declaration_stays_listed(project):
    fixtures = {}
    for index, (case, options) in enumerate(_DISPUTED.items()):
        path = f"tests/test_disputed_{index}.py"
        (project / path).write_bytes(_skip_module(**options))
        fixtures[path] = case
    (project / TARGET).write_bytes(_skip_module())
    _commit_fixture(project, "tests")
    report = _command(project, "run", "--preview", "--files", TARGET, NEIGHBOR, *fixtures)
    assert "1 test file(s) deselected by this platform's skip mark" in report
    for path, case in fixtures.items():
        assert path in report, case


def test_skipping_disabled_by_addopts_keeps_the_test_listed(project):
    assert _leave_out(project, _skip_module())
    with (project / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write('[tool.pytest.ini_options]\naddopts = "-p no:skipping"\n')
    assert not _leave_out(project, _skip_module())


def test_a_changed_runner_identity_runs_the_general_canary_even_beside_a_marked_part(project):
    config = {**graph_config.load_config(project / "dev/tools"), "programs": [{"name": "fixture-program", "marker": "slow"}]}
    tree, _ = trees.read_worktree(project, config)
    tree = {**tree, TARGET: b"import pytest\npytestmark = pytest.mark.slow\n"}
    accepted = {"seq": 1, "deps": "d", "python": "3.13", "config": "c" * 64,
                "programs": json.dumps({"fixture-program": "1", "@runner:python": "a"})}
    general, marked = graph_environment.mark_expr(config), graph_environment.mark_expr(config, "slow")
    for changed, expected in (({"@runner:python": "b"}, [general]),
                              ({"fixture-program": "2", "@runner:python": "b"}, [marked, general]),
                              ({"fixture-program": "2"}, [marked])):
        current = {**accepted, "programs": json.dumps({**json.loads(accepted["programs"]), **changed})}
        parts = graph_environment.canary_parts(accepted, current, tree, config=config, backend="python")
        assert [mark for mark, _ in parts] == expected, changed


def test_a_canary_part_with_every_file_left_out_falls_back(project):
    config = graph_config.load_config(project / "dev/tools")
    (project / "tests" / config["plugins"]["python"]["canary_folders"][0] / "test_canary.py").write_bytes(_skip_module())
    _commit_fixture(project, "tests")
    report = _command(project, "run", "--preview", "--files", TARGET, NEIGHBOR)
    assert "general canary: 1 file(s)" in report
    assert f"{NEIGHBOR}  general canary" in report
    assert not (project / ".git/test-graph").exists()


def _accept_with(root, **changed):
    """Record the environment this project has now as accepted, except for the parts in ``changed``.

    A key such as ``deps`` replaces that part; any other key replaces that entry of ``programs``.
    """
    folder, config = _record_passes(root, NEIGHBOR)
    config = graph_environment.scope_plugins(config, {TARGET})
    entry = graph_environment.environment_fingerprint(root, config=config)
    programs = json.loads(entry["programs"])
    for key, value in changed.items():
        if key in entry:
            entry[key] = value
        else:
            programs[key] = value
    entry["programs"] = json.dumps(programs, sort_keys=True, separators=(",", ":"))
    assert runner.write_board(folder, lambda board: board.update(fingerprints=[{**entry, "seq": board["seq"]}]),
                              config=config)


def _preview(root, *args):
    out, err = io.StringIO(), io.StringIO()
    status = cli.main(("run", "--preview", *args), out=out, err=err, start=root / "dev/tools")
    return status, out.getvalue(), err.getvalue()


def _more_tests(root, count, folder="tests", prefix="test_more"):
    names = [f"{folder}/{prefix}{index}.py" for index in range(count)]
    for name in names:
        (root / name).write_text("def test_it():\n    pass\n", encoding="utf-8")
    _commit_fixture(root, *names)
    return names


def test_a_committed_runner_file_change_alone_adds_the_canaries_and_goes_on(project, launches, monkeypatch):
    tools = project / "dev/tools"
    # Point identity at the project's own runner inputs. Only the bytes are read.
    for name in ("core/process.py", "languages/launch.py", "languages/interpreted.py", "languages/python/runner.py"):
        path = tools / "_test_graph" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    _commit_fixture(project, "dev/tools")
    monkeypatch.setattr(graph_paths, "tool_folder", lambda: tools)
    _command(project, "run", "--files", CANARY)
    launches.clear()
    launch = tools / "_test_graph/languages/launch.py"
    launch.write_bytes(b"# changed\n")
    _commit_fixture(project, "dev/tools")
    status, out, err = _preview(project, "--files", TARGET)
    assert status == 0 and err == "", err
    assert "general canary: 1 file(s)" in out and "tests/canary/test_canary.py" in out
    assert "counted apart from the 1 you asked for" in out
    assert not launches
    assert "environment accepted" in _command(project, "run", "--files", TARGET)
    assert launches == [[CANARY], [TARGET]]

    launches.clear()
    launch.write_bytes(b"# changed again\n")
    _commit_fixture(project, "dev/tools")
    _fail(monkeypatch, CANARY)
    _, err = _invoke(project, "run", "--files", NEIGHBOR, status=4)
    assert "environment not accepted" in err
    assert launches == [[CANARY]]


def test_approval_and_confirmation_are_needed_before_launch(project, launches):
    names = [CANARY, *_more_tests(project, 10)]
    _, err = _invoke(project, "run", "--files", *names, status=4)
    assert "refused before launch" in err
    _, err = _invoke(project, "run", "--maintainer-approved", "10", "--files", *names, status=4)
    assert "--maintainer-approved 10 does not match" in err and "use --maintainer-approved 11" in err
    assert not launches and not runner.find_store(project).exists()
    out = _command(project, "run", "--maintainer-approved", "11", "--files", *names)
    assert "ran 11 test file(s)" in out and launches == [[CANARY], names[1:]]

    launches.clear()
    with (project / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write('\n[project]\nname = "fixture"\ndependencies = ["example-package"]\n')
    _, err = _invoke(project, "run", "--files", CANARY, TARGET, status=3)
    assert "declared dependencies" in err and "--new-environment" in err and "running:" in err
    assert not launches
    _commit_fixture(project, "pyproject.toml")
    _command(project, "run", "--new-environment", "--files", CANARY, TARGET)
    assert launches == [[CANARY], [TARGET]]


@pytest.mark.parametrize("change, uncommitted", [
    ({"deps": "an older digest"}, False),
    ({"deps": "an older digest", "@files:python": "an older digest"}, False),
    ({"@files:python": "an older digest"}, True),
], ids=["other part", "other part with runner files", "uncommitted runner edit"])
def test_any_other_environment_difference_stops_once_naming_every_condition(project, change, uncommitted):
    if uncommitted:
        source = project / "dev/tools/_test_graph/core/example.py"
        source.parent.mkdir(parents=True)
        source.write_text("VALUE = 1\n", encoding="utf-8")
        _commit_fixture(project, "dev/tools/_test_graph/core/example.py")
        source.write_text("VALUE = 2\n", encoding="utf-8")
    names = _more_tests(project, 11)
    _accept_with(project, **change)
    status, out, err = _preview(project, "--files", *names)
    assert status == 3 and "--new-environment" in err
    assert "canary" in err and "11 test files exceed the routine limit of 10" in err
    assert "Ask the Maintainer to approve" in err and "then use --maintainer-approved 11" in err
    assert err.count("stopped:") == 1


def test_canaries_are_counted_apart_from_the_files_asked_for(project):
    names = _more_tests(project, 11)
    _accept_with(project, **{"@files:python": "an older digest"})
    status, out, err = _preview(project, "--files", *names[:10])
    assert status == 0 and "exceed" not in out and "10 you asked for" in out
    status, out, err = _preview(project, "--files", *names)
    assert "11 test files exceed the routine limit of 10" in out and "use --maintainer-approved 11" in out
    assert _preview(project, "--maintainer-approved", "11", "--files", *names)[1].count("exceed") == 0


def test_canaries_that_alone_pass_the_limit_need_an_approval_that_counts_them(project):
    _more_tests(project, 11, folder="tests/canary", prefix="test_check")  # 12 canary files with the first
    _accept_with(project, **{"@files:python": "an older digest"})
    status, out, err = _preview(project, "--files", TARGET)
    assert "13 test files exceed the routine limit of 10" in out and "use --maintainer-approved 13" in out
    assert "12 of them are environment-check files" in out
    assert "exceed" not in _preview(project, "--maintainer-approved", "13", "--files", TARGET)[1]


def test_marked_canaries_are_added_the_same_way(project):
    pyproject = project / "pyproject.toml"
    pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
        "programs = []", 'programs = [{name = "cairn-fixture-program", marker = "slow"}]')
        + '\n[tool.pytest.ini_options]\nmarkers = ["slow: slow tests"]\n', encoding="utf-8")
    (project / NEIGHBOR).write_text("import pytest\n\npytestmark = pytest.mark.slow\n\ndef test_it():\n    pass\n", encoding="utf-8")
    _commit_fixture(project, "pyproject.toml", NEIGHBOR)
    _accept_with(project, **{"cairn-fixture-program": "an older digest"})
    status, out, err = _preview(project, "--new-environment", "--files", TARGET)
    assert status == 0, err
    assert "marked canary (slow" in out and f"{NEIGHBOR}  marked canary" in out
    assert "counted apart from the 1 you asked for" in out


def test_the_accepted_files_list_reads_either_name_and_refuses_both(project):
    config = graph_config.load_config(project)
    line = f"* {TARGET} left out on purpose\n"
    new, old = project / "tests/graph_accepted.txt", project / "tests/board_accepted.txt"
    err = io.StringIO()
    assert status.read_accepted(project, config=config, err=err) == {} and err.getvalue() == ""
    old.write_text(line, encoding="utf-8")
    assert status.read_accepted(project, config=config, err=err) == {TARGET: "left out on purpose"}
    assert "rename tests/board_accepted.txt to tests/graph_accepted.txt" in err.getvalue()
    new.write_text(line, encoding="utf-8")
    with pytest.raises(ValueError, match="both tests/board_accepted.txt and tests/graph_accepted.txt"):
        status.read_accepted(project, config=config, err=io.StringIO())
    old.unlink()
    quiet = io.StringIO()
    assert status.read_accepted(project, config=config, err=quiet) == {TARGET: "left out on purpose"}
    assert quiet.getvalue() == ""
    new.write_text("* nowhere/test_x.py reason\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):  # the same checks on the new name
        status.read_accepted(project, config=config, err=io.StringIO())


def test_a_native_mark_needs_a_roster_that_runs_its_file():
    from dev.tools._test_graph.core import release as graph_release

    reader = graph_release
    marks = {NEIGHBOR + '::test_other_platform': reader.NativeMark('nt', None)}
    # Windows runs the file: no problem. Only Mac and Linux run it: refused.
    assert graph_release.native_roster_problems(marks, {
        'mac': {NEIGHBOR}, 'linux': {NEIGHBOR}, 'windows': {NEIGHBOR}}) == []
    problems = graph_release.native_roster_problems(marks, {
        'mac': {NEIGHBOR}, 'linux': {NEIGHBOR}, 'windows': set()})
    assert len(problems) == 1 and 'does not run its file' in problems[0]
    posix = {NEIGHBOR + '::test_other_platform': reader.NativeMark('posix', None)}
    assert graph_release.native_roster_problems(posix, {
        'mac': set(), 'linux': set(), 'windows': {NEIGHBOR}})
    assert graph_release.native_roster_problems(posix, {
        'mac': set(), 'linux': {NEIGHBOR}, 'windows': set()}) == []


@pytest.mark.parametrize("case, expected", [
    ("plain", {"a": 1}), ("missing", None), ("linked", None), ("oversized", None), ("not-utf8", None),
    ("invalid", None), ("duplicate", None), ("non-finite", None),
])
def test_a_json_file_is_read_only_when_plain_valid_and_within_its_limit(tmp_path, case, expected):
    path = tmp_path / "store" / "data.json"
    path.parent.mkdir()
    content = {"plain": b'{"a": 1}', "oversized": b'{"a": "' + b"x" * 64 + b'"}', "not-utf8": b'{"a": "\xff"}',
               "invalid": b'{"a": ', "duplicate": b'{"a": 1, "a": 2}', "non-finite": b'{"a": NaN}'}
    if case == "linked":
        (tmp_path / "real.json").write_bytes(b'{"a": 1}')
        make_symlink(path, tmp_path / "real.json")
    elif case != "missing":
        path.write_bytes(content[case])
    assert runner.read_json(path, 32) == expected
    if case == "oversized":
        with pytest.raises(Exception, match="read limit"):
            runner.read_json(path, 32, refuse_large=True)


def test_the_runnable_test_paths_are_listed_plain_files_under_the_root(project):
    config = graph_config.load_config(project / "dev/tools")
    make_symlink(project / "tests/test_linked.py", project / TARGET)
    listing = {name: None for name in (TARGET, NEIGHBOR, MISSING, "tests/test_linked.py", "tests/./test_target.py",
                                       "tests/../tests/test_target.py")}
    assert run.test_paths(project, listing, config=config) == [NEIGHBOR, TARGET]
    assert run.test_paths(project, listing, {TARGET, MISSING}, config=config) == [TARGET]


def test_a_release_refuses_a_project_python_with_no_saved_observation_and_starts_nothing(project, monkeypatch):
    import importlib

    process = importlib.import_module("dev.tools._test_graph.core.process")

    started = []
    monkeypatch.setattr(process, "run_child", lambda *args, **options: started.append(args))
    config = graph_config.load_config(project / "dev/tools")
    config["plugins"]["python"]["python_interpreter"] = sys.executable
    with pytest.raises(ValueError, match="no verifiable python identity"):
        graph_environment.release_identities(project, config, {TARGET})
    assert started == []


# Declared exception (internal hook): the session kernel's environment reader is replaced so the test names the
# recorded settings; a real record would need the per-worktree file the session tool writes.
def test_the_release_environment_drops_launch_controls_and_applies_only_settled_settings(tmp_path, monkeypatch):
    from dev.tools._test_graph.languages.python import runner as python_runner

    inherited = {"PYTEST_ADDOPTS": "-x", "PYTHONPATH": "/elsewhere", "CAIRN_FULL_SUITE": "1", "OLDPWD": "/x",
                 "CAIRN_NATIVE_RUN_EXTRA": "1", "PROJECT_TOKEN": "listed by the project", "CAIRN_JUNIT": "invocation"}
    for name, value in inherited.items():
        monkeypatch.setenv(name, value)
    settings = {"CAIRN_JUNIT": {"state": "settled", "value": "record"},
                "CAIRN_GSON": {"state": "settled", "value": "record"},
                "CAIRN_CARGO_HOME": {"state": "stale", "value": "old"},
                "PROJECT_TOKEN": {"state": "settled", "value": "x"},
                "NODE_OPTIONS": {"state": "settled", "value": "--require=/tmp/planted.js"}}
    kernel = graph_paths.session_kernel()
    monkeypatch.setattr(kernel, "read_environment", lambda root: {"settings": settings})
    declared = {"CAIRN_SETTING_NODE_OPTIONS": "--require=/tmp/planted.js", "CAIRN_SETTING_PROJECT_TOKEN": "x"}
    with monkeypatch.context() as patch:
        patch.setattr(kernel, "project_setting_variables", lambda root: declared)
        config = {"release_env_drop": ["project_token"], "pythonpath": ["src"]}
        env = python_runner.execution_environment(tmp_path, config=config)
        assert not {"PYTEST_ADDOPTS", "CAIRN_FULL_SUITE", "OLDPWD", "CAIRN_NATIVE_RUN_EXTRA", "PROJECT_TOKEN",
                    "CAIRN_CARGO_HOME", "NODE_OPTIONS"} & set(env)
        assert env["CAIRN_JUNIT"] == "invocation" and env["CAIRN_GSON"] == "record"
        assert env["CAIRN_SETTING_NODE_OPTIONS"] == "--require=/tmp/planted.js"
        assert env["PYTHONDONTWRITEBYTECODE"] == "1" and env["PYTHONNOUSERSITE"] == "1"
        assert env["PYTHONPATH"].split(os.pathsep) == [str(tmp_path / "src"), str(tmp_path)]
        monkeypatch.setenv("CAIRN_SETTING_NODE_OPTIONS", "invocation")
        monkeypatch.setenv("CAIRN_SETTING_PROJECT_TOKEN", "listed")
        env = python_runner.execution_environment(tmp_path, config={"release_env_drop": ["cairn_setting_project_token"]})
        assert env["CAIRN_SETTING_NODE_OPTIONS"] == "invocation" and "CAIRN_SETTING_PROJECT_TOKEN" not in env
    from tests.test_session_interpreter import _plain_repo, _write_binding
    root = _plain_repo(tmp_path, "malformed")
    _write_binding(root, '{"interpreter": "/existing/python", "declarations": []}')
    with pytest.raises(ValueError, match="Invalid environment declarations"):
        python_runner.execution_environment(root, config={})


def test_the_release_projection_passes_only_when_no_required_file_has_a_gap():
    from dev.tools._test_graph.core import status

    def explain(path, board):
        return "" if path == "a" else "stale"

    assert status.project({}, ["b", "a"], explain, admitted=True) == {
        "rows": ["a"], "gaps": {"b": "stale"}, "verdict": False}
    assert status.project({}, ["a"], explain, admitted=True)["verdict"] is True
    assert status.project({}, ["a"], explain, admitted=False) == {
        "rows": [], "gaps": {"a": "the candidate was not admitted"}, "verdict": False}


def test_pytest_launches_only_through_the_fixed_entry_and_returns_its_exit_status(tmp_path, monkeypatch):
    import importlib

    process = importlib.import_module("dev.tools._test_graph.core.process")

    monkeypatch.setattr(run, "RUN_TOTALS", {})
    env = process.child_env()
    assert python_runner.launch_pytest([sys.executable, "-m", "pytest", "--version"], cwd=tmp_path,
                                       env=env).returncode == 0
    assert run.RUN_TOTALS == {"launched": True}
    for argv, options in (([sys.executable, "-c", "print(1)"], {}), (["sh", "-c", "pytest"], {}),
                          ([sys.executable, "-m", "pytest"], {"shell": True})):
        with pytest.raises(ValueError, match="active interpreter"):
            python_runner.launch_pytest(argv, cwd=tmp_path, env=env, **options)


def _distribution(root, folder, name, version):
    entry = root / folder
    entry.mkdir(parents=True)
    (entry / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n", encoding="utf-8")


def test_watched_versions_come_from_the_installation_roots_and_ambiguity_is_refused(tmp_path):
    from importlib import metadata

    one, two, three = tmp_path / "one", tmp_path / "two", tmp_path / "three"
    _distribution(one, "demo-1.2.dist-info", "demo", "1.2")
    assert environment.measure_roots({"demo", "absent"}, {one, two}) == {
        "roots": sorted([str(one), str(two)]), "versions": {"absent": None, "demo": ["1.2", str(one)]}}
    _distribution(two, "demo-1.3.dist-info", "demo", "1.3")
    with pytest.raises(ValueError, match="ambiguous"):
        environment.measure_roots({"demo"}, {one, two})
    _distribution(three, "demo-2.0.dist-info", "other", "2.0")
    with pytest.raises(ValueError, match="invalid"):
        environment.measure_roots({"demo"}, {three})
    measured = environment.measure({"pytest"})
    version, root = measured["versions"]["pytest"]
    assert version == metadata.version("pytest") and root in measured["roots"]
    assert environment.measure(set()) == {"roots": [], "versions": {}}

    observed = environment.observe({"pytest"})
    assert observed["measurement"] == measured
    assert observed["imports"]["pytest"]["file"] == str(pytest.__file__)
    fingerprint = environment.identity(measured)
    assert environment.identity(dict(reversed(measured.items()))) == fingerprint
    changed = dict(measured, versions={"pytest": [version + ".1", root]})
    assert environment.identity(changed) != fingerprint


def test_a_changed_tools_pytest_version_changes_the_environment_and_the_release_origin(project, monkeypatch):
    from importlib import metadata

    from dev.tools._test_graph.core import release as graph_release

    config = graph_environment.scope_plugins(graph_config.load_config(project / "dev/tools"), {TARGET})
    first = graph_environment.environment_fingerprint(project, config=config)
    real = metadata.version
    monkeypatch.setattr(metadata, "version", lambda name: "0.0.1" if name == "pytest" else real(name))
    second = graph_environment.environment_fingerprint(project, config=config)
    assert first["programs"] != second["programs"]
    tree = graph_release.ExactTree.__new__(graph_release.ExactTree)
    candidate = graph_release.Candidate(project, "h", "t", "mac", "3.13.1", frozenset(), frozenset(), {}, frozenset(),
                                        10, tree, {}, {})
    assert candidate.origin(first)["environment"] != candidate.origin(second)["environment"]


def test_init_convert_converts_a_format_13_graph_keeping_file_records_and_python_results(project):
    pyproject = project / "pyproject.toml"
    table, _, entry = pyproject.read_text(encoding="utf-8").partition("\n[tool.test_graph.plugins.python]\n")
    pyproject.write_text(table + "".join(line + "\n" for line in entry.splitlines() if not line.startswith("tests =")),
                         encoding="utf-8")
    folder = project / ".git" / "test-graph"
    folder.mkdir()
    skips = {TARGET + "::test_it": {"outcome": "skipped", "phase": "setup", "reason": "host", "source": None}}
    result = {"key": {"test:" + TARGET: "digest"}, "commit": "", "seq": 1, "skipped": 1, "skips": skips,
              "seconds": 0, "worktree": "old"}
    old = {"format": 13, "seq": 1, "generation": "a" * 32, "pytestIni": "f" * 64,
           "fingerprints": [{"seq": 1, "deps": "d", "python": "3.13", "config": "c" * 64,
                             "programs": json.dumps({"@runner:pytest": "x", "@runner:no-pytest": "y"},
                                                    sort_keys=True, separators=(",", ":"))}],
           "files": {TARGET: {"pass": [result]}}}
    (folder / runner.GRAPH_NAME).write_text(json.dumps(runner._compact_board(old)), encoding="utf-8")
    _command(project, "init", "--convert")
    assert (folder / f"{Path(runner.GRAPH_NAME).stem}.format-13.json").is_file()
    board = runner.read_board(folder, config=graph_config.load_config(project / "dev/tools"))
    assert board["format"] == runner.FORMAT == 14 and "pytestIni" not in board
    assert board["files"][TARGET]["pass"][0]["key"] == {"test:" + TARGET: "digest"}
    assert board["files"][TARGET]["pass"][0]["skips"] == skips
    assert list(json.loads(board["fingerprints"][0]["programs"])) == ["@runner:python"]
