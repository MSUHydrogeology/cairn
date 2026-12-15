"""The session environment record validates and preserves confirmed entries.

Guards:
- templates.skills._lib._session.environment.declared_settings
- templates.skills._lib._session.environment.project_setting_variables
- templates.skills._lib._session.environment.folder_refusal
- templates.skills._lib._session.environment.read_environment
- templates.skills._lib._session.environment.set_environment
- templates.skills._lib._session.interpreter.resolve_interpreter
- dev/tools/_session/environment.py::check_environment
- dev/tools/_session/environment.py::environment_summary
- dev/tools/_session/environment.py::init_environment
- dev/tools/session.py::build_parser
- templates/skills/_lib/session.py
- templates.skills._lib._session.environment.check_environment
- templates.skills._lib._session.environment.set_host
- templates.skills._lib._session.interpreter.is_tracked_program
- templates.skills._lib.session.build_parser

Whole-file guard reasons:
templates/skills/_lib/session.py — program
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from tests._repo_root import repository_root
from tests._session_tree import install_session
from tests._windows_programs import make_symlink, place_program
from tests.test_session_interpreter import _plain_repo, _write_binding, _load


lifecycle = _load()


def _init(root, *args):
    script = repository_root(Path(__file__)) / 'dev/tools/session.py'
    return subprocess.run([sys.executable, str(script), 'environment', 'init', *args],
                          cwd=root, check=False, capture_output=True, text=True)


def test_init_previews_creates_keeps_and_replaces_a_binding(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    install_session(root, lib=repository_root(Path(__file__)) / 'dev/tools')
    cfg = root / '.git/cairn/local-env.json'
    preview = _init(root)
    assert preview.returncode == 0, preview.stderr
    assert '--confirm' in preview.stdout
    assert not cfg.parent.exists()
    command, = [line for line in preview.stdout.splitlines()
                if line.endswith(' dev/tools/session.py environment init --confirm')]
    shell = ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command'] if os.name == 'nt' else ['/bin/sh', '-c']
    confirmed = subprocess.run([*shell, command], cwd=root, check=False, capture_output=True, text=True, timeout=45)
    assert confirmed.returncode == 0, (confirmed.stdout, confirmed.stderr)
    interpreter = os.path.abspath(sys.executable)
    assert json.loads(cfg.read_text()) == {'interpreter': interpreter}

    existing = {'interpreter': str(tmp_path / 'absent'),
                'folders': {'scratch': {'not_used': True}}}
    cfg.write_text(json.dumps(existing))
    before = cfg.read_bytes()
    assert _init(root, '--confirm').returncode == 0
    assert cfg.read_bytes() == before
    assert _init(root, '--replace', '--confirm').returncode == 0
    assert json.loads(cfg.read_text()) == {**existing, 'interpreter': interpreter}


def test_init_uses_the_linked_worktrees_record(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    subprocess.run(['git', 'add', 'f.txt'], cwd=root, check=True)
    subprocess.run(['git', 'commit', '-qm', 'initial'], cwd=root, check=True)
    linked = root.parent / 'linked'
    subprocess.run(['git', 'worktree', 'add', '-qb', 'linked', str(linked)], cwd=root, check=True)
    cfg = root / '.git/worktrees/linked/cairn/local-env.json'
    assert _init(linked, '--confirm').returncode == 0
    assert json.loads(cfg.read_text()) == {'interpreter': os.path.abspath(sys.executable)}
    assert not (root / '.git/cairn').exists()


def test_record_updates_preserve_existing_entries_and_hard_links(tmp_path, capsys):
    root = _plain_repo(tmp_path, 'repo')
    section, name = 'folders', 'code'
    value = str(tmp_path / 'code')
    replacement = str(tmp_path / 'other')
    interpreter = str(Path(sys.executable).resolve())
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, section, name, value)
    cfg = _write_binding(root, json.dumps({'interpreter': interpreter}))
    original = cfg.read_bytes()
    other = tmp_path / 'hardlink'
    os.link(cfg, other)
    lifecycle.set_environment(root, section, name, value)
    assert other.read_bytes() == original
    assert json.loads(cfg.read_text())['interpreter'] == interpreter
    assert lifecycle.read_environment(root)[section][name]['state'] == 'stale'
    with pytest.raises(lifecycle.LifecycleError, match='--replace'):
        lifecycle.set_environment(root, section, name, replacement)
    lifecycle.set_environment(root, section, name, replacement, replace=True)
    assert lifecycle.read_environment(root)[section][name]['value'] == replacement
    assert 'before' in capsys.readouterr().out


def test_concurrent_writers_keep_both_entries(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    binding = {'interpreter': str(Path(sys.executable).resolve())}
    cfg = _write_binding(root, json.dumps(binding))
    script = repository_root(Path(__file__)) / 'dev/tools/session.py'
    section, names = 'folders', ('code', 'run')
    cmds = [[sys.executable, str(script), 'environment', 'set', section, name,
             json.dumps(str(tmp_path / name))] for name in names]
    processes = [subprocess.Popen(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for cmd in cmds]
    for process in processes:
        out, err = process.communicate(timeout=30)
        assert process.returncode == 0, (out, err)
    assert set(json.loads(cfg.read_text())[section]) == set(names)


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


def test_a_project_declares_settings_and_records_values_for_its_tests(tmp_path, capsys):
    root = _plain_repo(tmp_path, 'repo')
    cfg = _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    data = tmp_path / 'data'
    data.mkdir()
    original = cfg.read_bytes()
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, 'settings', 'DATA_DIR', str(data))
    assert cfg.read_bytes() == original
    for name, kind in (('DATA_DIR', 'path'), ('LABEL', 'text')):
        lifecycle.set_environment(root, 'declarations', name, {'kind': kind, 'description': name})
    assert lifecycle.declared_settings(root) == {'DATA_DIR': ('path', 'DATA_DIR'), 'LABEL': ('text', 'LABEL')}
    summary = lifecycle.environment_summary(root)
    assert lifecycle.project_setting_variables(root) == {}
    assert lifecycle.project_setting_variables(root, include_unset=True) == {
        'CAIRN_SETTING_DATA_DIR': None, 'CAIRN_SETTING_LABEL': None}
    lifecycle.set_environment(root, 'settings', 'DATA_DIR', str(data))
    lifecycle.set_environment(root, 'settings', 'LABEL', 'run one')
    assert lifecycle.environment_summary(root) != summary
    assert lifecycle.project_setting_variables(root) == {
        'CAIRN_SETTING_DATA_DIR': str(data), 'CAIRN_SETTING_LABEL': 'run one'}
    lifecycle.set_environment(root, 'settings', 'LABEL', {'not_used': True}, replace=True)
    assert lifecycle.project_setting_variables(root) == {'CAIRN_SETTING_DATA_DIR': str(data)}
    for name, value in (('CAIRN_OWN', 'x'), ('OTHER', 'x'), ('LABEL', 'AKIAIOSFODNN7EXAMPLE'),
                        ('DATA_DIR', 'relative/path'), ('DATA_DIR', str(root / 'inside')), ('LABEL', 'a\u2028b'), ('LABEL', 'a\u202eb')):
        with pytest.raises(lifecycle.LifecycleError):
            lifecycle.set_environment(root, 'settings', name, value, replace=True)
    changed = {'kind': 'text', 'description': 'Input'}
    before = cfg.read_bytes()
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, 'declarations', 'DATA_DIR', changed)
    assert cfg.read_bytes() == before
    lifecycle.set_environment(root, 'declarations', 'DATA_DIR', changed, replace=True)
    assert lifecycle.project_setting_variables(root) == {}
    lifecycle.set_environment(root, 'settings', 'DATA_DIR', 'relative/path')
    assert lifecycle.read_environment(root)['settings']['DATA_DIR']['state'] == 'settled'
    # Simulate a worktree with a leftover value, bypassing the writer's clearing step.
    cfg_data = json.loads(cfg.read_text())
    cfg_data['declarations']['DATA_DIR']['kind'] = 'path'
    cfg.write_text(json.dumps(cfg_data))
    assert lifecycle.read_environment(root)['settings']['DATA_DIR']['state'] == 'stale'
    assert lifecycle.project_setting_variables(root) == {}
    del cfg_data['declarations']['DATA_DIR']
    cfg.write_text(json.dumps(cfg_data))
    assert lifecycle.read_environment(root)['settings']['DATA_DIR']['state'] == 'undeclared'
    assert lifecycle.project_setting_variables(root) == {}
    capsys.readouterr()
    lifecycle.check_environment(root)
    assert 'DATA_DIR' in capsys.readouterr().out
    for text in ('not json', '[]', '{"A": {"kind": "path"}}', '{"a": {"kind": "path", "description": "x"}}',
                 '{"CAIRN_X": {"kind": "path", "description": "x"}}', '{"A": {"kind": "list", "description": "x"}}',
                 '{"A": {"kind": "text", "description": "x"}, "A": {"kind": "text", "description": "y"}}'):
        cfg.write_text('{"interpreter": "/existing/python", "declarations": ' + text + '}')
        before = cfg.read_bytes()
        with pytest.raises(lifecycle.LifecycleError) as refusal:
            lifecycle.project_setting_variables(root)
        message = str(refusal.value)
        assert message.strip() and message.splitlines() == [message]
        assert cfg.read_bytes() == before


def test_program_links_check_both_path_and_target(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    outside = tmp_path / 'program'
    outside.write_text('test')
    outside.chmod(0o700)
    link = tmp_path / 'link'
    make_symlink(link, outside)
    lifecycle.set_environment(root, 'interpreters', 'python', {'path': str(link), 'version': '1'})
    assert lifecycle.read_environment(root)['interpreters']['python']['state'] == 'settled'
    inside = root / 'program'
    inside.write_text('test')
    inside.chmod(0o700)
    link.unlink()
    make_symlink(link, inside)
    assert lifecycle.read_environment(root)['interpreters']['python']['state'] == 'settled'


def test_folder_refuses_raw_values_before_file_access(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail('The invalid path reached a filesystem call')

    with monkeypatch.context() as patch:
        patch.setattr(Path, 'resolve', unexpected)
        patch.setattr(os, 'stat', unexpected)
        for value in ('F:/path;another', 'F:/path:stream', 'C:x', '//host/share/x',
                      r'\\host\share\x', r'\\?\C:\x', r'\\.\C:\x',
                      r'/\host\share\x', r'\/host/share/x'):
            assert lifecycle.folder_refusal(value, tmp_path, separator=';', windows=True)


def test_tracked_program_is_stale_and_unusable(tmp_path):
    root = _plain_repo(tmp_path, 'repo')
    program = root / 'program'
    program.write_text('tracked')
    program.chmod(0o700)
    _write_binding(root, json.dumps({'interpreter': '/existing/python'}))
    value = {'path': str(program), 'version': '1'}
    lifecycle.set_environment(root, 'interpreters', 'python', value)
    assert lifecycle.read_environment(root)['interpreters']['python']['state'] == 'settled'
    subprocess.run(['git', 'add', '-f', 'program'], cwd=root, check=True)
    entry = lifecycle.read_environment(root)['interpreters']['python']
    assert entry['state'] == 'stale' and entry['value'] is None
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.set_environment(root, 'interpreters', 'node', value)


def test_check_and_start_only_run_programs_when_versions_requested(tmp_path):
    from tests.test_session_interpreter import _commit, _run
    root = _plain_repo(tmp_path, 'repo')
    tools = install_session(root, lib=repository_root(Path(__file__)) / 'dev/tools')
    (tools / 'intent.py').write_text('pass\n', encoding='utf-8')
    _commit(root)
    missing_check = _run(root, 'environment', 'check')
    for missing in (missing_check, _run(root, 'session-start')):
        assert missing.returncode == 0, (missing.stdout, missing.stderr)
        assert 'dev/tools/session.py environment init' in missing.stdout
    names = ('code', 'run', 'packages', 'scratch', 'durable')
    assert all(re.search(rf'^folders\.{name}: unsettled\. .+\S', missing_check.stdout, re.MULTILINE)
               for name in names)
    marker = tmp_path / 'ran'
    program = tmp_path / 'python-version'
    expected = 'Python 3.13.13'
    target = place_program(program, f'#!{sys.executable}\n'
                           'import sys\nfrom pathlib import Path\n'
                           'assert sys.argv[1:] == ["--version"]\n'
                           f'Path({str(marker)!r}).touch()\nprint({expected!r})\n')
    selected = target
    if os.name != 'nt':
        selected = tmp_path / 'selected-python'
        make_symlink(selected, target)
    cfg = _write_binding(root, json.dumps({'interpreter': str(Path(sys.executable).resolve()),
        'interpreters': {'python': {'path': str(selected), 'version': expected},
                         'node': {'path': str(tmp_path / 'absent'), 'version': 'v1'}}}))
    before = cfg.read_bytes()
    plain = _run(root, 'environment', 'check')
    assert plain.returncode == 0 and 'interpreters.node: stale' in plain.stdout
    assert 'compilers.cc: unsettled' in plain.stdout and not marker.exists()
    start = _run(root, 'session-start')
    assert start.returncode == 0 and not marker.exists()
    assert re.search(r'environment: 1 settled, 1 stale, \d+ unsettled', start.stdout)
    checked = _run(root, 'environment', 'check', '--versions')
    assert checked.returncode == 0 and f'interpreters.python: version matches: {expected}' in checked.stdout
    assert marker.exists() and cfg.read_bytes() == before
    changed = 'Python 9.9.9'
    body = f'#!{sys.executable}\nprint({changed!r})\n'
    if os.name == 'nt':
        place_program(program, body)
    else:
        replacement = place_program(tmp_path / 'different-python-version', body)
        selected.unlink()
        make_symlink(selected, replacement)
    drift = _run(root, 'environment', 'check', '--versions')
    assert drift.returncode == 0 and f'interpreters.python: version drift: {changed}' in drift.stdout
    assert cfg.read_bytes() == before


def test_version_check_refuses_oversized_output(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit, _run
    root = _source_repo(tmp_path)
    _commit(root)
    program = place_program(tmp_path / 'noisy', f'#!{sys.executable}\nprint("x" * 5000, end="")\n')
    config = _write_binding(root, json.dumps({'interpreter': str(Path(sys.executable).resolve()),
        'interpreters': {'python': {'path': str(program), 'version': '1'}}}))
    before = config.read_bytes()
    checked = _run(root, 'environment', 'check', '--versions')
    assert checked.returncode == 0
    [version_row] = [line for line in checked.stdout.splitlines()
                     if line.startswith('interpreters.python:')]
    assert re.search(r'\b4 KB\b', version_row)
    assert 'x' * 50 not in checked.stdout + checked.stderr
    assert config.read_bytes() == before


def test_set_host_preview_validation_replacement_and_wsl_preservation(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit, _run
    import shutil
    root = _source_repo(tmp_path)
    shutil.copy2(repository_root(Path(__file__)) / 'dev/tools/remote.py', root / 'dev/tools/remote.py')
    _commit(root)
    import importlib.util
    import py_compile
    marker = tmp_path / 'alternate-cache-ran'
    planted = tmp_path / 'alternate.py'
    planted.write_text(f'import pathlib\npathlib.Path({str(marker)!r}).write_text("ran")\n')
    cache = Path(importlib.util.cache_from_source(str(root / 'dev/tools/remote.py')))
    cache.parent.mkdir(exist_ok=True)
    py_compile.compile(str(planted), cfile=str(cache), doraise=True,
                       invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    cfg = tmp_path / 'remotes.json'
    wsl = {'wsl': 'test-distro', 'os': 'posix', 'checkout': '/code', 'transfer': '/transfer',
           'transfer_windows': 'C:/transfer', 'python': '/python'}
    cfg.write_text(json.dumps({'wsl': wsl}))
    env = dict(os.environ, CAIRN_REMOTES=str(cfg))
    command = [sys.executable, 'dev/tools/session.py', 'environment', 'set-host', 'linux',
               '--ssh', 'example', '--os', 'posix', '--checkout', '/code',
               '--transfer', '/transfer', '--python', '/python']
    before = cfg.read_bytes()
    preview = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True)
    assert preview.returncode == 0
    assert any('example' in line and '/transfer' in line
               for line in preview.stdout.splitlines())
    assert cfg.read_bytes() == before
    write = subprocess.run(command + ['--confirm'], cwd=root, env=env, text=True, capture_output=True)
    assert write.returncode == 0, write.stderr
    hosts = json.loads(cfg.read_text())
    assert hosts['wsl'] == wsl and hosts['linux']['ssh'] == 'example'
    if os.name == 'posix':
        assert cfg.stat().st_mode & 0o777 == 0o600
    after = cfg.read_bytes()
    assert subprocess.run(command + ['--confirm'], cwd=root, env=env, capture_output=True).returncode != 0
    assert cfg.read_bytes() == after
    bad = command.copy()
    bad[bad.index('posix')] = 'invalid'
    assert subprocess.run(bad + ['--confirm', '--replace'], cwd=root, env=env, capture_output=True).returncode != 0
    assert cfg.read_bytes() == after
    missing = command[:command.index('--python')]
    assert subprocess.run(missing + ['--confirm'], cwd=root, env=env, capture_output=True).returncode != 0
    assert cfg.read_bytes() == after
    assert subprocess.run(command + ['--confirm', '--replace'], cwd=root, env=env, capture_output=True).returncode == 0
    assert not marker.exists()
    assert not (root / '.git/cairn/local-env.json').exists()
    interpreter = str(Path(sys.executable).resolve())
    record = _write_binding(root, json.dumps({'interpreter': interpreter}))
    assert lifecycle.resolve_interpreter(root) == (interpreter, 'local-env.json')
    invalid = json.dumps({'interpreter': interpreter, 'hosts': {}})
    record.write_text(invalid, encoding='utf-8')
    with pytest.raises(lifecycle.LifecycleError, match=r'local-env\.json'):
        lifecycle.resolve_interpreter(root)
    assert record.read_text(encoding='utf-8') == invalid


def test_set_host_concurrent_and_link_handling(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit
    import shutil
    root = _source_repo(tmp_path)
    shutil.copy2(repository_root(Path(__file__)) / 'dev/tools/remote.py', root / 'dev/tools/remote.py')
    _commit(root)
    cfg = tmp_path / 'remotes.json'
    env = dict(os.environ, CAIRN_REMOTES=str(cfg))
    base = [sys.executable, 'dev/tools/session.py', 'environment', 'set-host']
    suffix = ['--ssh', 'example', '--os', 'posix', '--checkout', '/code', '--transfer', '/transfer', '--python', '/python', '--confirm']
    processes = [subprocess.Popen(base + [name] + suffix, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for name in ('one', 'two')]
    for process in processes:
        # Allow Windows startup plus the host writer's 30-second lock wait.
        out, err = process.communicate(timeout=60 if os.name == 'nt' else 30)
        assert process.returncode == 0, (out, err)
    assert set(json.loads(cfg.read_text())) == {'one', 'two'}
    old = cfg.read_bytes()
    hard = tmp_path / 'hard'
    os.link(cfg, hard)
    assert subprocess.run(base + ['three'] + suffix, cwd=root, env=env, capture_output=True).returncode == 0
    assert hard.read_bytes() == old
    link = tmp_path / 'link'
    link.symlink_to(cfg)
    env['CAIRN_REMOTES'] = str(link)
    assert subprocess.run(base + ['four'] + suffix, cwd=root, env=env, capture_output=True).returncode != 0


def test_set_host_requires_remote_module(tmp_path):
    from tests.test_session_interpreter import _source_repo, _commit
    root = _source_repo(tmp_path)
    _commit(root)
    cfg = tmp_path / 'remotes.json'
    env = dict(os.environ, CAIRN_REMOTES=str(cfg))
    result = subprocess.run([sys.executable, 'dev/tools/session.py', 'environment', 'set-host', 'one',
        '--ssh', 'example', '--os', 'posix', '--checkout', '/code', '--transfer', '/transfer', '--python', '/python', '--confirm'],
        cwd=root, env=env, text=True, capture_output=True)
    assert result.returncode == 1 and 'Traceback' not in result.stderr
    assert not (root / 'dev/tools/remote.py').exists()
    assert not cfg.exists()
