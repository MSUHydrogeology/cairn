"""Promises of the test graph store's reader and writer.

Guards:
- dev.tools._test_graph.core.store.read_board
- dev.tools._test_graph.core.store.write_board
"""

import io
import json
import sys
from pathlib import Path

import pytest

from dev.tools._test_graph.core import select, store as runner
from tests._repo_root import repository_root

TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"
MISSING = "tests/test_missing.py"


@pytest.fixture
def store(tmp_path):
    root = repository_root(Path(__file__))
    folder = tmp_path / "test-graph"
    folder.mkdir()
    return folder, select.load_config(root / "dev/tools")


def _result(key):
    return {"key": key, "commit": "a" * 40, "seq": 1, "skipped": 0,
            "seconds": 0.1, "worktree": "fixture"}


def test_keeps_complete_result_keys_and_saved_skips(store):
    folder, config = store
    pytest_hash = "0" * 64
    shared = {"file:dev/module.py": "shared digest"}
    first = {**shared, "test:" + TARGET: "first digest"}
    second = {**shared, "test:" + NEIGHBOR: "second digest"}
    skips = {NEIGHBOR + "::test_other": {"outcome": "skipped", "phase": "setup", "reason": "requires native nt test host",
                                         "source": {"kind": "mark"}}}
    files = {TARGET: {"pass": [_result(first)]},
             NEIGHBOR: {"pass": [{**_result(second), "skipped": 1, "skips": skips}]}}

    def change(board):
        board.update(seq=1, files=files)

    assert runner.write_board(folder, pytest_hash, change, config=config)
    saved = json.loads((folder / runner._GRAPH_NAME).read_bytes())
    pairs = set(first.items()) | set(second.items())
    assert {tuple(pair) for pair in saved["keyTable"]} == pairs
    assert len(saved["keyTable"]) == len(pairs)
    reopened = runner.read_board(folder, pytest_hash, config=config)
    assert reopened["files"] == files

    def unnamed(board):
        board["files"][NEIGHBOR]["pass"][0]["skips"] = {}

    assert not runner.write_board(folder, pytest_hash, unnamed, io.StringIO(), config=config)
    assert runner.read_board(folder, pytest_hash, config=config)["files"] == files


@pytest.mark.parametrize("version", [11, 12])
def test_format_11_graph_converts_on_write_and_keeps_its_results(store, version):
    folder, config = store
    pytest_hash = "0" * 64
    key = {"file:dev/module.py": "shared digest", "test:" + TARGET: "digest"}
    kept = {TARGET: {"pass": [_result(key)]}}
    files = {**kept, NEIGHBOR: {"pass": [{**_result({"test:" + NEIGHBOR: "digest"}), "skipped": 1}]}}
    old = runner._empty_board(pytest_hash) | {"seq": 1, "files": files}
    if version == 12:
        old = runner._compact_board(old) | {"certification": {TARGET: {"key": [0]}}}
    else:
        old["certification"] = {TARGET: {"key": key}}
    path = folder / runner._GRAPH_NAME
    raw = json.dumps(old | {"format": version}).encode()
    path.write_bytes(raw)
    err = io.StringIO()
    assert runner.write_board(folder, pytest_hash, lambda board: None, err, config=config)
    backup = folder / f"graph-{sys.platform}.format-{version}.json"
    assert backup.read_bytes() == raw
    assert backup.name in err.getvalue()
    saved = json.loads(path.read_bytes())
    assert saved["format"] == runner.FORMAT and "keyTable" in saved and "certification" not in saved
    reopened = runner.read_board(folder, pytest_hash, config=config)
    assert reopened["seq"] == 1
    assert reopened["files"] == kept  # a result that counts skips without naming them is dropped


def _stub_bytes(runner):
    return json.dumps({"format": 99, "movedTo": runner._GRAPH_NAME}).encode()


def test_earlier_results_stay_in_place_and_an_exact_pointer_allows_rebuilding(store):
    folder, config = store
    pytest_hash = "0" * 64
    target = folder / runner._GRAPH_NAME
    earlier_name = folder / f"board-{sys.platform}.json"
    earlier_folder = folder.parent / "promise-board-4"
    earlier_folder.mkdir()
    earlier_path = earlier_folder / runner._GRAPH_NAME
    old = json.dumps(runner._empty_board(pytest_hash) | {"format": 11, "seq": 1}).encode()
    set_aside = folder.parent / "saved-graph.json"
    target.write_bytes(b'{"format": 3}')
    err = io.StringIO()
    assert not runner.write_board(folder, pytest_hash, lambda board: None, err, config=config)
    assert "rebuild" in err.getvalue()
    target.unlink()
    for path in (earlier_name, earlier_path):
        path.write_bytes(old)
        err = io.StringIO()
        assert not runner.write_board(folder, pytest_hash, lambda board: board.update(seq=2), err, config=config)
        assert "set it aside and rebuild" in err.getvalue()
        assert runner.read_board(folder, pytest_hash, config=config)["seq"] == 0
        assert path.read_bytes() == old
        path.rename(set_aside.with_name(f"saved-{path.parent.name}-{path.name}"))

    stub = _stub_bytes(runner)
    earlier_name.write_bytes(stub)
    legacy_blob = folder / "blobs" / ("a" * 40)
    legacy_blob.parent.mkdir()
    legacy_blob.write_bytes(b"earlier snapshot")
    assert runner.write_board(folder, pytest_hash, lambda board: board.update(seq=1), config=config)
    assert runner.read_board(folder, pytest_hash, config=config)["seq"] == 1
    assert earlier_name.read_bytes() == stub
    assert legacy_blob.read_bytes() == b"earlier snapshot"


@pytest.mark.parametrize("limit", ["candidate-bytes", "existing-bytes", "key-references"])
def test_write_refuses_over_limit_evidence_before_preparing_a_replacement(store, monkeypatch, limit):
    folder, config = store
    pytest_hash = "0" * 64
    ref = {"test:" + TARGET: "digest"}
    assert runner.write_board(folder, pytest_hash, lambda board: None, config=config)
    path = folder / runner._GRAPH_NAME
    original = path.read_bytes()
    if limit == "existing-bytes":
        monkeypatch.setattr(runner, "_BOARD_LIMIT", len(original) - 1)
    elif limit == "candidate-bytes":
        monkeypatch.setattr(runner, "_BOARD_LIMIT", len(original))
    else:
        monkeypatch.setattr(runner, "_MAX_KEY_REFERENCES", 0)

    def change(board):
        board.update(seq=1, files={TARGET: {"pass": [_result(ref)]}})

    err = io.StringIO()
    assert not runner.write_board(folder, pytest_hash, change, err, config=config,
                                  prepare=lambda: pytest.fail("refused graph reached prepare"))
    assert "read limit" in err.getvalue() or "key references" in err.getvalue()
    assert path.read_bytes() == original


def test_read_accepts_translated_keys_and_refuses_malformed_references(store):
    folder, config = store
    pytest_hash = "0" * 64
    path = folder / runner._GRAPH_NAME
    key = {"test:" + TARGET: "digest"}
    result = {"key": [0], "commit": "", "seq": 1, "skipped": 0, "seconds": 0, "worktree": "old"}
    translated = {"format": runner.FORMAT, "seq": 1, "generation": "a" * 32, "pytestIni": pytest_hash,
                  "fingerprints": [], "keyTable": [list(item) for item in key.items()],
                  "files": {TARGET: {"pass": [result]}}}
    path.write_text(json.dumps(translated), encoding="utf-8")
    board = runner.read_board(folder, pytest_hash, config=config)
    assert board["files"][TARGET]["pass"][0]["key"] == key

    translated["keyTable"].append(["test:" + TARGET, "other digest"])
    for invalid in ([0, 1], [True], [2]):
        result["key"] = invalid
        path.write_text(json.dumps(translated), encoding="utf-8")
        assert runner.read_board(folder, pytest_hash, config=config)["seq"] == 0


def test_only_the_replace_being_refused_reads_as_the_graph_file_in_use(store, capsys):
    folder, config = store

    def change(board):
        board.update(seq=1, files={})

    def prepare():
        raise PermissionError("a check before the replace was refused")

    assert not runner.write_board(folder, "0" * 64, change, config=config, prepare=prepare)
    shown = capsys.readouterr().err
    assert "PermissionError" in shown and "in use" not in shown
