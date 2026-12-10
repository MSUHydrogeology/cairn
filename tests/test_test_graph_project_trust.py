"""Project program lookup and tracked compiler identity.

Guards:
- dev/tools/_test_graph/languages/native.py::project_program
- dev/tools/_test_graph/languages/native.py::same_folder
- dev/tools/_test_graph/languages/build.py::identity
- dev/tools/_test_graph/core/select.py::result_keys
- dev/tools/_test_graph/core/store.py::certify_command
"""
import importlib
from pathlib import Path

import pytest

from dev.tools._test_graph.core import select
build = importlib.import_module("dev.tools._test_graph.languages.build")
shared = importlib.import_module("dev.tools._test_graph.languages.native")


def test_network_path_is_refused_before_a_file_call(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        pytest.fail('filesystem accessed before network path refusal')
    monkeypatch.setattr(Path, 'resolve', fail)
    with pytest.raises(ValueError, match='network'):
        shared.project_program('//example.invalid/share/cc', 'CAIRN_CC', None, root=tmp_path)


def test_tracked_compiler_identity_does_not_execute_or_depend_on_contents(monkeypatch, tmp_path):
    compiler = tmp_path / 'tools' / 'cc'
    compiler.parent.mkdir()
    marker = tmp_path / 'marker'
    compiler.write_text(f'#!/bin/sh\ntouch {marker}\n')
    compiler.chmod(0o755)
    monkeypatch.setattr(shared, 'head_tracked', lambda root: {})
    monkeypatch.setattr(shared, 'committed_file', lambda root, tracked, name: (compiler, compiler.read_bytes()))
    first = build._compiler('cc', tmp_path, {'cc': 'tools/cc'})
    compiler.write_text(f'#!/bin/sh\ntouch {marker}\n# changed\n')
    second = build._compiler('cc', tmp_path, {'cc': 'tools/cc'})
    assert first == second
    assert first['project_input'] == 'tools/cc'
    assert not marker.exists()


def test_absolute_case_alias_inside_checkout_is_refused(tmp_path):
    compiler = tmp_path / 'cc'
    compiler.write_text('')
    compiler.chmod(0o755)
    alias = str(compiler).upper()
    if not Path(alias).exists():
        pytest.skip('filesystem is case-sensitive')
    with pytest.raises(ValueError, match='inside the checkout'):
        shared.project_program(alias, 'CAIRN_CC', None, root=tmp_path)


def test_project_input_is_a_test_guard():
    config = {'plugins': {'c': {'tests': 'tests', 'setup': 'src/setup.c', 'cc': 'tools/cc'}},
              'roots': [{'path': 'tests', 'kind': 'tests'}], 'testsPrefix': 'tests/', 'rootFiles': set(), 'kinds': {'tests/': 'tests'}}
    tree = {'tests/test_a.c': b'', 'tools/cc': b'blob'}
    assert 'tools/cc' in select._plugin_test_guards(tree, config)['tests/test_a.c']


def test_certify_does_not_run_a_tracked_compiler(monkeypatch, tmp_path):
    import io
    import json
    import subprocess
    from types import SimpleNamespace
    from dev.tools._test_graph.core import store

    compiler = tmp_path / 'tools' / 'cc'
    compiler.parent.mkdir()
    marker = tmp_path / 'marker'
    compiler.write_text(f'#!/bin/sh\ntouch {marker}\n')
    compiler.chmod(0o755)
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'tools/cc'], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Fixture', '-c', 'user.email=f@example.test',
                    'commit', '-qm', 'fixture'], check=True)
    monkeypatch.setattr(shared, 'refuse_host', lambda: None)
    monkeypatch.setattr(shared, 'source_hashes', lambda *args, **kwargs: {})
    monkeypatch.setattr(build, '_sdk', lambda: {'path': '/sdk', 'version': 'test'})
    monkeypatch.setattr(store, 'read_accepted', lambda *args, **kwargs: {})
    monkeypatch.setattr(select, 'read_worktree', lambda *args: ({}, {}))
    monkeypatch.setattr(store, '_with_skip_mark_leftout', lambda tree, config: config)
    monkeypatch.setattr(store, 'board_report', lambda *args, **kwargs: {'files': {}})
    monkeypatch.setattr(store, '_on_host', lambda report, config: report)
    monkeypatch.setattr(store, '_scope_plugins', lambda config, files: config)
    monkeypatch.setattr(store, '_deps_part', lambda *args, **kwargs: 'deps')
    monkeypatch.setattr(store, 'pytest_hash', lambda *args, **kwargs: 'pytest')
    measured = []
    monkeypatch.setattr(store, '_is_admitted', lambda board, value: measured.append(value) or False)
    monkeypatch.setattr(store, '_certify_core', lambda: SimpleNamespace(project=lambda *args, **kwargs: {'gaps': []}))
    monkeypatch.setattr(store, '_general_files', lambda tree, config: [])
    config = {'plugins': {'c': {'cc': 'tools/cc'}}, 'skip_folder': '', 'testsPrefix': 'tests/',
              'hash': 'a' * 64, 'roots': [], 'runPlugins': ('c',), 'program_folders': [], 'home_files': [],
              'programs': [], 'settingsHash': 'settings'}
    result = store.certify_command(tmp_path, {'seq': 1, 'files': {}}, None, io.StringIO(), io.StringIO(), config=config)
    assert result == 1
    assert measured and '@runner:c' in json.loads(measured[0]['programs'])
    assert not marker.exists()


def test_result_key_contains_each_committed_program_sha256(monkeypatch, tmp_path):
    import hashlib
    (tmp_path / '.git').mkdir()
    (tmp_path / 'src').mkdir()
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tools').mkdir()
    (tmp_path / 'tools/cc').write_text('first')
    (tmp_path / 'setup.c').write_text('void setup(void) {}\n')
    (tmp_path / 'tests/test_a.c').write_text('void test_a(void) {}\n')
    (tmp_path / 'pyproject.toml').write_text('''[tool.test_graph]
roots = [{path = "tests", kind = "tests"}, {path = "src", kind = "code"}]
pytest_config = "pyproject.toml"
root_files = []
canary_folders = []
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
skip_plugin = ""
guard_marker = ""
[tool.test_graph.plugins.c]
tests = "tests"
setup = "setup.c"
canaries = ["tests/test_a.c"]
cc = "tools/cc"
''')
    config = select.load_config(tmp_path)
    blob1, blob2 = '1' * 40, '2' * 40
    monkeypatch.setattr(select, '_read_local_blobs', lambda root, blobs: {
        blob: {blob1: b'first', blob2: b'second'}[blob] for blob in blobs})
    tree = {'tests/test_a.c': b'void test_a(void) {}\n', 'setup.c': b'void setup(void) {}\n',
            'tools/cc': blob1.encode()}
    ids = {'tests/test_a.c': '3' * 40, 'setup.c': '4' * 40, 'tools/cc': blob1}
    first = select.result_keys(tree, ids, config)['tests/test_a.c']['input:tools/cc']
    ids['tools/cc'] = blob2
    second = select.result_keys(tree, ids, config)['tests/test_a.c']['input:tools/cc']
    assert first == hashlib.sha256(b'first').hexdigest()
    assert second == hashlib.sha256(b'second').hexdigest()


def test_external_compiler_change_changes_identity(tmp_path):
    root = tmp_path / 'checkout'
    root.mkdir()
    compiler = tmp_path / 'cc'
    def write(suffix):
        compiler.write_text('#!/bin/sh\ncase "$1" in --version) echo "stub compiler";; '
                            '*) echo \'#define __VERSION__ "stub-1"\';; esac\n# ' + suffix + '\n')
        compiler.chmod(0o755)
    write('first')
    first = build._compiler('cc', root, {'cc': str(compiler)})
    write('second')
    second = build._compiler('cc', root, {'cc': str(compiler)})
    assert first['version'] == second['version'] == 'stub compiler'
    assert first['sha256'] != second['sha256']


def test_bare_program_uses_record_then_environment_override(monkeypatch, tmp_path):
    from types import SimpleNamespace
    root = tmp_path / 'checkout'
    root.mkdir()
    recorded, override = tmp_path / 'recorded', tmp_path / 'override'
    for path in (recorded, override):
        path.write_text('#!/bin/sh\n')
        path.chmod(0o755)
    kernel = SimpleNamespace(read_environment=lambda root: {
        'compilers': {'cc': {'state': 'settled', 'value': {'path': str(recorded), 'version': '1'}}}})
    monkeypatch.setattr(select, '_kernel', lambda: kernel)
    monkeypatch.delenv('CAIRN_CC', raising=False)
    assert shared.project_program('cc', 'CAIRN_CC', None, root=root, name='cc')[0] == recorded
    monkeypatch.setenv('CAIRN_CC', str(override))
    assert shared.project_program('cc', 'CAIRN_CC', None, root=root, name='cc')[0] == override
    assert shared.project_program(str(recorded), 'CAIRN_CC', None, root=root, name='cc')[0] == recorded


def test_two_distinct_compiler_versions_are_recorded_in_role_order(monkeypatch, tmp_path):
    root = tmp_path / 'checkout'
    root.mkdir()
    cc, cxx = tmp_path / 'cc', tmp_path / 'cxx'
    for path, version in ((cc, 'C-only-17'), (cxx, 'CXX-only-23')):
        path.write_text('#!/bin/sh\ncase "$1" in --version) echo "' + version + '";; '
                        '*) echo \'#define __VERSION__ "' + version + '"\';; esac\n')
        path.chmod(0o755)
    monkeypatch.setattr(shared, 'refuse_host', lambda: None)
    monkeypatch.setattr(shared, 'source_hashes', lambda *args, **kwargs: {})
    monkeypatch.setattr(build, '_sdk', lambda: {'path': '/sdk', 'version': 'test'})
    identity = build.identity('cpp', root, config={'plugins': {'cpp': {'cc': str(cc), 'cxx': str(cxx)}}})
    assert identity['tools']['cxx']['version'] == 'CXX-only-23'
    assert identity['tools']['cc']['version'] == 'C-only-17'
    assert identity['version'] == 'CXX-only-23'
