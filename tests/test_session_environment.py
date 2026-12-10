"""The session environment record validates and preserves confirmed entries.

Guards:
- templates/skills/_lib/_session/environment.py
- templates/skills/_lib/_session/interpreter.py
- templates/skills/_lib/session.py

Whole-file guard reasons:
templates/skills/_lib/_session/environment.py — the tests exercise the reader and writer.
templates/skills/_lib/_session/interpreter.py — the reader uses its Git-admin loader.
templates/skills/_lib/session.py — the command exposes the writer.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests._repo_root import repository_root
from tests.test_session_interpreter import _plain_repo, _write_binding, _load


lifecycle = _load()


def test_record_updates_preserve_existing_entries_and_hard_links(tmp_path, capsys):
    root = _plain_repo(tmp_path, 'repo')
    with pytest.raises(lifecycle.LifecycleError, match='install'):
        lifecycle.set_environment(root, 'folders', 'code', str(tmp_path / 'code'))
    cfg = _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    original = cfg.read_bytes()
    other = tmp_path / 'hardlink'
    os.link(cfg, other)
    lifecycle.set_environment(root, 'folders', 'code', str(tmp_path / 'code'))
    assert other.read_bytes() == original
    assert json.loads(cfg.read_text())['interpreter'] == '/existing/python'
    assert lifecycle.read_environment(root)['folders']['code']['state'] == 'stale'
    with pytest.raises(lifecycle.LifecycleError, match='--replace'):
        lifecycle.set_environment(root, 'folders', 'code', str(tmp_path / 'other'))
    lifecycle.set_environment(root, 'folders', 'code', str(tmp_path / 'other'), replace=True)
    assert lifecycle.read_environment(root)['folders']['code']['value'] == str(tmp_path / 'other')
    assert 'before' in capsys.readouterr().out


def test_concurrent_writers_keep_both_entries(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    cfg = _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    script = repository_root(Path(__file__)) / 'dev/tools/session.py'
    cmds = [[sys.executable, str(script), 'environment', 'set', 'folders', name, json.dumps(str(tmp_path / name))]
            for name in ('code', 'run')]
    processes = [subprocess.Popen(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for cmd in cmds]
    for process in processes:
        out, err = process.communicate(timeout=30)
        assert process.returncode == 0, (out, err)
    assert set(json.loads(cfg.read_text())['folders']) == {'code', 'run'}


def test_credentials_checked_on_read_and_write_without_echoing_values(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    cfg = _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    for secret in ('AKIAIOSFODNN7EXAMPLE', 'ghp_' + 'a' * 36, 'xoxb-' + 'a' * 46, 'glpat-' + 'a' * 30, 'Ab1' * 8):
        value = {'service': secret, 'account': 'name'}
        with pytest.raises(lifecycle.LifecycleError) as exc:
            lifecycle.set_environment(root, 'credentials', 'key', value)
        assert secret not in str(exc.value)
        cfg.write_text(json.dumps({'interpreter': '/existing/python', 'credentials': {'key': value}}))
        with pytest.raises(lifecycle.LifecycleError) as exc:
            lifecycle.read_environment(root)
        assert secret not in str(exc.value)
        cfg.write_text(json.dumps({'interpreter': '/existing/python'}))
    for name, value in [('env', {'env': 'API_KEY'}), ('keychain', {'service': 'service', 'account': 'account'}), ('file', {'file': str(tmp_path / 'secret')})]:
        lifecycle.set_environment(root, 'credentials', name, value)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, 'credentials', 'inside', {'file': str(root / 'secret')})


def test_program_links_check_both_path_and_target(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    outside = tmp_path / 'program'
    outside.write_text('test')
    outside.chmod(0o700)
    link = tmp_path / 'link'
    link.symlink_to(outside)
    lifecycle.set_environment(root, 'interpreters', 'python', {'path': str(link), 'version': '1'})
    assert lifecycle.read_environment(root)['interpreters']['python']['state'] == 'settled'
    inside = root / 'program'
    inside.write_text('test')
    inside.chmod(0o700)
    link.unlink()
    link.symlink_to(inside)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.read_environment(root)


def test_tracked_program_is_stale_and_unusable(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    program = root / 'program'
    program.write_text('tracked')
    program.chmod(0o700)
    subprocess.run(['git', 'add', 'program'], cwd=root, check=True)
    _write_binding(root, json.dumps({'interpreter': '/existing/python', 'interpreters': {'python': {'path': str(program), 'version': '1'}}}))
    entry = lifecycle.read_environment(root)['interpreters']['python']
    assert entry['state'] == 'stale' and entry['value'] is None
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, 'interpreters', 'node', {'path': str(program), 'version': '1'})


def test_check_and_start_only_run_programs_when_versions_requested(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit, _run
    root = _source_repo(tmp_path)
    _commit(root)
    marker = tmp_path / 'ran'
    program = tmp_path / 'python-version'
    program.write_text('#!/bin/sh\nprintf "Python 3.13.13\\n"\ntouch "' + str(marker) + '"\n')
    program.chmod(0o700)
    cfg = _write_binding(root, json.dumps({'interpreter': str(Path(sys.executable).resolve()),
        'interpreters': {'python': {'path': str(program), 'version': 'Python 3.13.13'},
                         'node': {'path': str(tmp_path / 'absent'), 'version': 'v1'}}}))
    before = cfg.read_bytes()
    plain = _run(root, 'environment', 'check')
    assert plain.returncode == 0 and 'interpreters.node: stale' in plain.stdout
    assert 'compilers.cc: unsettled' in plain.stdout and not marker.exists()
    start = _run(root, 'session-start')
    assert start.returncode == 0 and 'environment:' in start.stdout and not marker.exists()
    checked = _run(root, 'environment', 'check', '--versions')
    assert checked.returncode == 0 and 'interpreters.python: version matches: Python 3.13.13' in checked.stdout
    assert marker.exists() and cfg.read_bytes() == before
    program.write_text('#!/bin/sh\nprintf "Python 9.9.9\\n"\n')
    drift = _run(root, 'environment', 'check', '--versions')
    assert 'interpreters.python: version drift: Python 9.9.9' in drift.stdout
    assert cfg.read_bytes() == before


def test_version_check_refuses_oversized_output(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit, _run
    root = _source_repo(tmp_path)
    _commit(root)
    program = tmp_path / 'noisy'
    program.write_text('#!/bin/sh\n/usr/bin/yes x | /usr/bin/head -c 5000\n')
    program.chmod(0o700)
    _write_binding(root, json.dumps({'interpreter': str(Path(sys.executable).resolve()),
        'interpreters': {'python': {'path': str(program), 'version': '1'}}}))
    checked = _run(root, 'environment', 'check', '--versions')
    assert checked.returncode == 0 and 'output exceeded 4 KB' in checked.stdout
