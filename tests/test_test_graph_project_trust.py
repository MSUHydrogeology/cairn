"""Project program lookup and tracked compiler identity.

Guards:
- dev/tools/_test_graph/languages/launch.py::project_program
- dev/tools/_test_graph/languages/launch.py::same_folder
- dev/tools/_test_graph/languages/build.py::identity
- dev/tools/_test_graph/languages/build.py::run
- dev/tools/_test_graph/languages/build.py::read_log
- dev/tools/_test_graph/core/keys.py::result_keys
- dev/tools/_test_graph/core/status.py::status_command
- dev/tools/test_graph.py::main
- dev.tools._test_graph.languages.build.interface
- dev.tools._test_graph.languages.build.interface.project_inputs
- dev.tools._test_graph.languages.build.interface.project_settings
- dev.tools._test_graph.languages.build.interface.validate_settings
- dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py
- dev/tools/_test_graph/core/guards.py::plugin_test_guards
- dev/tools/_test_graph/core/config.py::settings_hash
- dev/tools/_test_graph/languages/build.py::_compiler
- dev/tools/_test_graph/languages/build.py::_project_build
- dev/tools/_test_graph/languages/build.py::dependencies
- dev/tools/_test_graph/languages/build.py::read_report
- dev/tools/_test_graph/languages/launch.py::validate_report

Whole-file guard reasons:
dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py — program
"""
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from dev.tools._test_graph.core import config as graph_config, guards, keys as graph_keys, paths as graph_paths, trees
from tests._repo_root import repository_root

build = importlib.import_module("dev.tools._test_graph.languages.build")
shared = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")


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
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    compiler = tmp_path / 'cc'
    compiler.write_text('')
    compiler.chmod(0o755)
    alias = Path(str(compiler).upper())
    inside_checkout = alias if alias.exists() else compiler
    assert shared.project_program(str(inside_checkout), 'CAIRN_CC', None, root=tmp_path)[0].samefile(compiler)
    subprocess.run(['git', '-C', str(tmp_path), 'add', '-f', 'cc'], check=True)
    with pytest.raises(ValueError, match='checkout-relative'):
        shared.project_program(str(inside_checkout), 'CAIRN_CC', None, root=tmp_path)


def test_project_input_is_a_test_guard():
    config = {'plugins': {'c': {'tests': 'tests', 'setup': 'src/setup.c', 'cc': 'tools/cc'}},
              'roots': [{'path': 'tests', 'kind': 'tests'}], 'testsPrefix': 'tests/', 'rootFiles': set(), 'kinds': {'tests/': 'tests'}}
    tree = {'tests/test_a.c': b'', 'tools/cc': b'blob'}
    assert 'tools/cc' in guards.plugin_test_guards(tree, config)['tests/test_a.c']


def test_status_does_not_run_a_tracked_compiler(monkeypatch, tmp_path):
    import io
    import json
    import subprocess
    from dev.tools._test_graph.core import environment, status

    compiler = tmp_path / 'tools' / 'cc'
    compiler.parent.mkdir()
    marker = tmp_path / 'marker'
    compiler.write_text(f'#!/bin/sh\ntouch {marker}\n')
    compiler.chmod(0o755)
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'tools/cc'], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Fixture', '-c', 'user.email=f@example.test',
                    'commit', '-qm', 'fixture'], check=True)
    monkeypatch.setattr(shared, 'source_hashes', lambda *args, **kwargs: {})
    monkeypatch.setattr(build, '_sdk', lambda: {'path': '/sdk', 'version': 'test'})
    monkeypatch.setattr(status, 'read_accepted', lambda *args, **kwargs: {})
    monkeypatch.setattr(trees, 'read_worktree', lambda *args: ({}, {}))
    monkeypatch.setattr(status, 'with_skip_mark_leftout', lambda tree, config: config)
    monkeypatch.setattr(status, 'board_report', lambda *args, **kwargs: {'files': {}})
    monkeypatch.setattr(status, '_on_host', lambda report, config: report)
    monkeypatch.setattr(environment, 'scope_plugins', lambda config, files: config)
    monkeypatch.setattr(environment, '_deps_part', lambda *args, **kwargs: 'deps')
    measured = []
    monkeypatch.setattr(status, 'is_admitted', lambda board, value: measured.append(value) or False)
    monkeypatch.setattr(status, 'render_board', lambda *args, **kwargs: None)
    monkeypatch.setattr(status, 'project', lambda *args, **kwargs: {'gaps': []})
    monkeypatch.setattr(environment, 'marking_canary_files', lambda tree, config: [])
    config = {'plugins': {'c': {'cc': 'tools/cc'}}, 'skip_folder': '', 'testsPrefix': 'tests/',
              'hash': 'a' * 64, 'roots': [], 'runPlugins': ('c',), 'program_folders': [], 'home_files': [],
              'programs': [], 'settingsHash': 'settings', 'packagePrefix': ''}
    result = status.status_command(tmp_path, {'seq': 1, 'files': {}}, None, io.StringIO(), io.StringIO(), config=config)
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
    (tmp_path / 'Makefile').write_text('all:')
    (tmp_path / 'setup.c').write_text('void setup(void) {}\n')
    (tmp_path / 'tests/test_a.c').write_text('void test_a(void) {}\n')
    (tmp_path / 'pyproject.toml').write_text('''[tool.test_graph]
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
[tool.test_graph.plugins.c]
tests = "tests"
setup = "setup.c"
canaries = ["tests/test_a.c"]
cc = "tools/cc"
build = ["make", "-f", "Makefile"]
build_files = ["Makefile"]
''')
    config = graph_config.load_config(tmp_path)
    blob1, blob2 = '1' * 40, '2' * 40
    monkeypatch.setattr(trees, 'read_local_blobs', lambda root, blobs: {
        blob: {blob1: b'first', blob2: b'second'}[blob] for blob in blobs})
    tree = {'tests/test_a.c': b'void test_a(void) {}\n', 'setup.c': b'void setup(void) {}\n',
            'tools/cc': blob1.encode(), 'Makefile': blob1.encode()}
    ids = {'tests/test_a.c': '3' * 40, 'setup.c': '4' * 40, 'tools/cc': blob1, 'Makefile': blob1}
    keys = graph_keys.result_keys(tree, ids, config)['tests/test_a.c']
    first = keys['input:tools/cc']
    assert keys['input:Makefile'] == hashlib.sha256(b'first').hexdigest()
    ids['tools/cc'] = blob2
    ids['Makefile'] = blob2
    second = graph_keys.result_keys(tree, ids, config)['tests/test_a.c']['input:tools/cc']
    assert first == hashlib.sha256(b'first').hexdigest()
    assert second == hashlib.sha256(b'second').hexdigest()
    assert graph_keys.result_keys(tree, ids, config)['tests/test_a.c']['input:Makefile'] == second
    changed = dict(config['plugins']['c'], build=['make', '-f', 'Makefile', 'other'])
    table = {'plugins': config['plugins']}
    assert graph_config.settings_hash(table) != graph_config.settings_hash({'plugins': {'c': changed}})


@pytest.mark.native("posix")
def test_untracked_compiler_change_changes_identity_in_caller_and_acquisition(tmp_path):
    root = tmp_path / 'checkout'
    root.mkdir()
    acquisition = tmp_path / 'acquisition'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    subprocess.run(['git', 'init', '-q', str(acquisition)], check=True)
    compiler = root / 'cc'
    def write(suffix):
        compiler.write_text('#!/bin/sh\ncase "$1" in --version) echo "stub compiler";; '
                            '*) echo \'#define __VERSION__ "stub-1"\';; esac\n# ' + suffix + '\n')
        compiler.chmod(0o755)
    write('first')
    first = build._compiler('cc', root, {'cc': str(compiler)})
    assert build._compiler('cc', acquisition, {'cc': str(compiler)}, environment_root=root) == first
    write('second')
    second = build._compiler('cc', root, {'cc': str(compiler)})
    assert first['version'] == second['version'] == 'stub compiler'
    assert first['sha256'] != second['sha256']


def test_bare_program_uses_record_then_environment_override(monkeypatch, tmp_path):
    root = tmp_path / 'checkout'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    recorded, override = tmp_path / 'recorded', tmp_path / 'override'
    for path in (recorded, override):
        path.write_text('#!/bin/sh\n')
        path.chmod(0o755)
    monkeypatch.setattr(graph_paths.session_kernel(), 'read_environment', lambda root: {
        'compilers': {'cc': {'state': 'settled', 'value': {'path': str(recorded), 'version': '1'}}}})
    monkeypatch.delenv('CAIRN_CC', raising=False)
    assert shared.project_program('cc', 'CAIRN_CC', None, root=root, name='cc')[0] == recorded
    monkeypatch.setenv('CAIRN_CC', str(override))
    assert shared.project_program('cc', 'CAIRN_CC', None, root=root, name='cc')[0] == override
    assert shared.project_program(str(recorded), 'CAIRN_CC', None, root=root, name='cc')[0] == recorded


@pytest.mark.native("posix")
def test_two_distinct_compiler_versions_are_recorded_in_role_order(monkeypatch, tmp_path):
    root = tmp_path / 'checkout'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    cc, cxx = tmp_path / 'cc', tmp_path / 'cxx'
    for path, version in ((cc, 'C-only-17'), (cxx, 'CXX-only-23')):
        path.write_text('#!/bin/sh\ncase "$1" in --version) echo "' + version + '";; '
                        '*) echo \'#define __VERSION__ "' + version + '"\';; esac\n')
        path.chmod(0o755)
    monkeypatch.setattr(shared, 'source_hashes', lambda *args, **kwargs: {})
    monkeypatch.setattr(build, '_sdk', lambda: {'path': '/sdk', 'version': 'test'})
    identity = build.identity('cpp', root, config={'plugins': {'cpp': {'cc': str(cc), 'cxx': str(cxx)}}})
    assert identity['tools']['cxx']['version'] == 'CXX-only-23'
    assert identity['tools']['cc']['version'] == 'C-only-17'
    assert identity['version'] == 'CXX-only-23'


def _project_build_fixture(tmp_path, monkeypatch, mode='good'):
    import hashlib
    import sys
    root = tmp_path / 'checkout'
    root.mkdir()
    (root / 'scripts').mkdir()
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    files = []
    for folder in ('a', 'b'):
        path = root / folder / 'test_same.c'
        path.parent.mkdir()
        path.write_text('')
        files.append((f'{folder}/test_same.c', path))
    script = root / 'scripts/build'
    script.write_text(f'#!{sys.executable} -I\n' + '''import os, pathlib
build = pathlib.Path(os.environ['CAIRN_BUILD_DIR'])
(build / 'credential').write_text(os.environ.get('CAIRN_PLANTED_SECRET', 'absent'))
rows = [line.split('\\t', 1) for line in os.environ['CAIRN_TESTS'].splitlines()]
for index, source in rows:
    if MODE == 'missing' and index == '1':
        continue
    path = build / ('test-' + index)
    if MODE == 'duplicate' and index == '1':
        os.link(build / 'test-0', path)
        continue
    if MODE == 'linked' and index == '1':
        path.symlink_to(build / 'test-0')
        continue
    path.write_text('#!/bin/sh\\nprintf "%' + 's" ' + repr(source) + '\\n')
    path.chmod(0o700)
'''.replace('MODE', repr(mode)))
    script.chmod(0o700)
    state = object.__new__(build.Build)
    state.language, state.row, state.root = 'c', build.ROWS['c'], root
    state.strict = False
    state.scratch, state.build, state.harness = scratch, scratch / 'build', root / 'harness'
    state.build.mkdir()
    state.harness.mkdir()
    state.config = {'toolFolder': 'dev/tools', 'plugins': {'c': {'build': ['scripts/build'], 'build_files': []}}}
    wrapper = repository_root(Path(__file__)) / 'dev/tools' / build.WRAPPER
    state.runtime = {'tools': {}, 'wrapper_sha256': hashlib.sha256(wrapper.read_bytes()).hexdigest()}
    state.verified = set()
    state.env = process.child_env()
    state.verify = lambda name: wrapper if name.endswith(build.WRAPPER) else root / name
    monkeypatch.setenv('CAIRN_PLANTED_SECRET', 'not-for-child')
    return state, files


@pytest.mark.native("posix")
def test_project_build_strips_credentials_and_separates_same_stem_tests(tmp_path, monkeypatch):
    import subprocess
    state, files = _project_build_fixture(tmp_path, monkeypatch)
    outputs, records = build._project_build(state, files)
    assert (state.build / 'credential').read_text() == 'absent'
    assert records == []
    commit = 'a' * 40
    expected = {'path': '/compiler', 'version': '1'}
    for name, path in files:
        origin = subprocess.check_output(outputs[name], text=True)
        assert origin == str(path)
        raw = (f'commit\t{commit}\nruntime\t/compiler\t1\nfile\t{name}\t{origin}\n'
               f'plan\t{name}\tcase\ncase\t{name}\tcase\tpassed\t0.1\nend\n').encode()
        report = build.read_report(raw, 0, name, commit, expected)
        request = {'commit': commit, 'root': str(state.root),
                   'files': [{'path': name, 'absolute': str(path)}]}
        evidence = shared.validate_report(report, request, expected, {}, {}, backend='c')
        assert list(evidence['files']) == [name]
        assert evidence['files'][name]['outcomes']['case']['passed']
    assert outputs[files[0][0]] != outputs[files[1][0]]


@pytest.mark.native("posix")
@pytest.mark.parametrize('mode', ['missing', 'duplicate', 'linked'])
def test_project_build_refuses_missing_and_duplicate_outputs(tmp_path, monkeypatch, mode):
    state, files = _project_build_fixture(tmp_path, monkeypatch, mode)
    with pytest.raises(ValueError) as exc:
        build._project_build(state, files)
    first, second = state.build / 'test-0', state.build / 'test-1'
    assert first.is_file()
    assert (state.build / 'credential').read_text() == 'absent'
    if mode == 'missing':
        assert isinstance(exc.value.__cause__, FileNotFoundError)
        assert exc.value.__cause__.filename == str(second)
        assert not second.exists()
    else:
        assert exc.value.__cause__ is None
        assert first.samefile(second)
        assert second.is_symlink() == (mode == 'linked')


def _wrapper_compiler_stub(tmp_path, compiler):
    program = tmp_path / compiler
    program.write_text(f'#!{sys.executable} -I\n' + r'''from pathlib import Path
import sys

args = sys.argv[1:]
if args == ['--version']:
    print(f'fixture {Path(sys.argv[0]).name}')
elif args == ['-dM', '-E', '-']:
    print('#define FIXTURE_COMPILER 1')
elif args[:1] == ['-M']:
    flags = ['-cpp'] if Path(sys.argv[0]).name == 'gfortran' else []
    if len(args) != len(flags) + 2 or args[1:-1] != flags:
        raise SystemExit(f'unexpected dependency arguments: {args!r}')
    source = args[-1].replace('$', '$$').replace('#', r'\#').replace(' ', r'\ ')
    print(f'fixture.o: {source}')
elif len(args) == 4 and args[0] == '-c' and args[2] == '-o':
    Path(args[3]).write_bytes(b'fixture object\0' + Path(args[1]).read_bytes())
else:
    raise SystemExit(f'unexpected compiler arguments: {args!r}')
''', encoding='utf-8')
    program.chmod(0o700)
    return str(program)


@pytest.mark.native("posix")
@pytest.mark.parametrize('compiler,role,suffix,source', [
    ('clang', 'cc', '.c', 'int f(void) { return 42; }\n'),
    ('clang++', 'cxx', '.cpp', 'int f() { return 42; }\n'),
    ('gfortran', 'fc', '.f90', 'integer function f()\nf = 42\nend function f\n'),
])
def test_wrapper_keeps_compiler_outputs_and_logs_dependencies(tmp_path, compiler, role, suffix, source):
    program = shutil.which(compiler)
    if program is None and sys.platform == 'linux':
        program = _wrapper_compiler_stub(tmp_path, compiler)
    if program is None:
        pytest.skip(f'{compiler} is not installed')
    wrapper = repository_root(Path(__file__)) / 'dev/tools' / build.WRAPPER
    src, log = tmp_path / ('example' + suffix), tmp_path / 'compiler.log'
    src.write_text(source)
    direct = subprocess.run([program, '--version'], capture_output=True, check=True)
    probe = subprocess.run([sys.executable, '-I', str(wrapper), program, str(log), role, '--version'],
                           capture_output=True, check=True)
    assert (probe.stdout, probe.stderr) == (direct.stdout, direct.stderr)
    assert not log.exists()
    args = ['-dM', '-E', '-']
    direct = subprocess.run([program, *args], input=b'', capture_output=True)
    probe = subprocess.run([sys.executable, '-I', str(wrapper), program, str(log), role, *args],
                           input=b'', capture_output=True)
    assert (probe.returncode, probe.stdout, probe.stderr) == (direct.returncode, direct.stdout, direct.stderr)
    assert not log.exists()
    direct_obj, wrapped_obj = tmp_path / 'direct.o', tmp_path / 'wrapped.o'
    subprocess.run([program, '-c', str(src), '-o', str(direct_obj)], check=True)
    subprocess.run([sys.executable, '-I', str(wrapper), program, str(log), role,
                    '-c', str(src), '-o', str(wrapped_obj)], check=True)
    assert direct_obj.read_bytes() == wrapped_obj.read_bytes()
    records = build.read_log(log)
    assert len(records) == 1
    assert records[0]['program'] == program and records[0]['role'] == role
    assert str(src) in build.dependencies(records[0]['dependencies'])


@pytest.mark.native("posix")
def test_project_build_records_the_two_compilers_in_invocation_order(tmp_path, monkeypatch):
    import shutil
    if shutil.which('make', path='/usr/bin:/bin') is None:
        pytest.skip('make is not installed on the fixed PATH')
    state, files = _project_build_fixture(tmp_path, monkeypatch)
    for role, text in (('cc', 'first-compiler'), ('cxx', 'second-compiler')):
        program = tmp_path / role
        program.write_text('#!/bin/sh\ncase "$1" in --version) echo ' + text + ';; '
                           '-M) printf "output: %s\\n" "${2}";; *) :;; esac\n')
        program.chmod(0o700)
        state.runtime['tools'][role] = {'path': str(program), 'version': text}
    makefile = state.root / 'Makefile'
    makefile.write_text(f'''all:
\t$(CC) -c {files[0][1]} -o /dev/null
\t$(CXX) -c {files[0][1]} -o /dev/null
\tprintf '#!/bin/sh\\nexit 0\\n' > $(CAIRN_BUILD_DIR)/test-0
\tprintf '#!/bin/sh\\nexit 0\\n' > $(CAIRN_BUILD_DIR)/test-1
\tchmod +x $(CAIRN_BUILD_DIR)/test-0 $(CAIRN_BUILD_DIR)/test-1
''')
    state.config['plugins']['c']['build'] = ['make', '-f', 'Makefile']
    state.config['plugins']['c']['build_files'] = ['Makefile']
    checked = []
    state.check = lambda paths, sources: checked.append((paths, sources))
    outputs, records = build._project_build(state, files)
    assert list(outputs) == [name for name, _ in files]
    assert [record['program'] for record in records] == [str(tmp_path / 'cc'), str(tmp_path / 'cxx')]
    assert [record['version'] for record in records] == ['first-compiler', 'second-compiler']
    assert len(checked) == 2


def test_compiled_runner_validates_and_binds_build_settings():
    runner = build.interface('c')
    entry = {'tests': 'tests', 'setup': 'setup.c', 'canaries': ['tests/test_a.c'],
             'cc': str(Path('/usr/bin/cc').absolute()), 'build': ['scripts/build', '--release'],
             'build_files': ['Makefile', 'cmake/options.cmake']}
    runner['validate_settings'](entry)
    assert runner['project_inputs'](entry) == {'scripts/build', 'Makefile', 'cmake/options.cmake'}
    assert runner['project_settings'](entry) == {key: entry[key] for key in ('cc', 'build', 'build_files')}
    with pytest.raises(ValueError, match='build_files'):
        runner['validate_settings']({**entry, 'build': ['make'], 'build_files': []})
    with pytest.raises(ValueError, match='build_files'):
        runner['validate_settings']({**entry, 'build_files': ['../secret']})
    linked = {'tests': 'tests', 'setup': 'setup.c', 'canaries': ['tests/test_a.c'],
              'link': ['-framework', 'Accelerate', '-llapack']}
    runner['validate_settings'](linked)
    assert runner['project_settings'](linked) == {'link': linked['link']}
    for bad in ({**linked, 'link': ['-L/tmp', '-lx']}, {**linked, 'link': ['-framework']}, {**entry, 'link': ['-lm']}):
        with pytest.raises(ValueError, match='link:'):
            runner['validate_settings'](bad)


def _compiled_project(tmp_path, strict, bypass):
    root = tmp_path / 'project'
    tools = root / 'dev/tools'
    tools.mkdir(parents=True)
    source = repository_root(Path(__file__)) / 'dev/tools'
    for name in ('test_graph.py', 'tool_startup.py'):
        shutil.copyfile(source / name, tools / name)
    for name in ("_bounded", '_test_graph', '_source_analysis', '_session', '_git_read'):
        shutil.copytree(source / name, tools / name, ignore=shutil.ignore_patterns('__pycache__'))
    outside = tmp_path / 'external.h'
    outside.write_text('int outside;\n')
    compiler = tmp_path / 'toolchain/bin/cc'
    compiler.parent.mkdir(parents=True)
    compiler.write_text('#!/bin/sh\n' + '''case "$1" in
    --version) echo 'fixture compiler' ;;
    -dM) echo '#define __VERSION__ "fixture-1"' ;;
    -M) printf 'out: %s %s %s\\n' "$2" "$3" "$4" ;;
esac
''')
    compiler.chmod(0o700)
    test = 'tests/c/test_fixture.c'
    for name in ('AGENTS.md', 'src/setup.c', test, 'prebuilt/header.PCH', 'scripts/build'):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('int fixture(void) { return 1; }\n')
    (root / 'prebuilt/header.PCH').write_bytes(b'\0' * (2 * 1024 * 1024 + 1))
    program = root / 'scripts/build'
    program.write_text(f'#!{sys.executable} -I\n' + '''import os
from pathlib import Path
import shlex
import subprocess

root = Path(__file__).resolve().parent.parent
index, source = os.environ['CAIRN_TESTS'].split('\\t')
compiler = BYPASS or os.environ['CC']
subprocess.run([compiler, '-c', source, str(root / 'prebuilt/header.PCH'), OUTSIDE], check=True)
output = Path(os.environ['CAIRN_BUILD_DIR']) / ('test-' + index)
output.write_text('#!/bin/sh\\nprintf "commit\\\\t%s\\\\nruntime\\\\t%s\\\\tfixture-1\\\\n'
                  'file\\\\t%s\\\\t%s\\\\nplan\\\\t%s\\\\tcase\\\\ncase\\\\t%s\\\\tcase\\\\tpassed\\\\t0.1\\\\nend\\\\n" '
                  '"$CAIRN_COMMIT" "$CAIRN_RUNTIME" "$CAIRN_TEST" ' + shlex.quote(source)
                  + ' "$CAIRN_TEST" "$CAIRN_TEST" > "$CAIRN_REPORT"\\n')
output.chmod(0o700)
'''.replace('BYPASS', repr(str(compiler) if bypass else '')).replace('OUTSIDE', repr(str(outside))))
    program.chmod(0o700)
    (root / 'pyproject.toml').write_text(f'''[tool.test_graph]
roots = [{{path = "tests", kind = "tests"}}, {{path = "src", kind = "code"}}]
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
[tool.test_graph.plugins.c]
tests = "tests/c"
setup = "src/setup.c"
canaries = ["{test}"]
build = ["scripts/build"]
{('strict_inputs = true' if strict else '')}
''')
    for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=Fixture', '-c', 'user.email=test@example.test',
                                               '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture']):
        subprocess.run(['git', *args], cwd=root, capture_output=True, check=True)
    return root, test, outside.resolve(), compiler


@pytest.mark.native('posix')
@pytest.mark.parametrize(('strict', 'bypass', 'refusal'), [
    (False, False, ''), (True, False, 'a compile input'), (True, True, 'recorded by the wrapper'),
])
def test_compiled_inputs_are_local_evidence_and_strict_mode_is_opt_in(tmp_path, monkeypatch, strict, bypass, refusal):
    root, test, outside, compiler = _compiled_project(tmp_path, strict, bypass)
    monkeypatch.setenv('CAIRN_CC', str(compiler))

    def graph(*args):
        return subprocess.run([sys.executable, '-B', 'dev/tools/test_graph.py', *args], cwd=root,
                              capture_output=True, text=True, timeout=60)

    run = graph('run', '--files', test)
    assert run.returncode == (4 if refusal else 0), run.stdout + run.stderr
    if refusal:
        assert refusal in run.stderr
        return
    store = root / '.git/test-graph'
    result = json.loads((store / 'runs.jsonl').read_text().splitlines()[-1])
    compiled, = result['compiled']
    assert compiled['additional_inputs'] == [str(outside)]
    assert compiled['files'] == [test]
    assert [(row['role'], row['version']) for row in compiled['compilers']] == [('cc', 'fixture compiler')]
    assert str(outside) not in (store / f'graph-{sys.platform}.json').read_text()

    reused = graph('run', '--files', test)
    assert reused.returncode == 0 and 'ran 0 test file(s)' in reused.stdout, reused.stdout + reused.stderr
    checked = graph('status')
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert str(outside) not in checked.stdout

    prebuilt = root / 'prebuilt/header.PCH'
    original = prebuilt.read_bytes()
    prebuilt.write_text('changed precompiled bytes\n')
    assert 'test_fixture.c: stale' in graph('status').stdout
    prebuilt.write_bytes(original)
    with (root / 'pyproject.toml').open('a', encoding='utf-8') as table:
        table.write('strict_inputs = true\n')
    assert 'test_fixture.c: stale' in graph('status').stdout


def test_compiler_log_refuses_malformed_records(tmp_path):
    log = tmp_path / 'compiler.log'
    record = {"program": "/bin/cc", "role": "cc", "args": ["-c"],
              "cwd": str(tmp_path), "dependencies": ""}
    log.write_text(json.dumps(record) + "\n", encoding="utf-8")
    assert build.read_log(log) == [record]
    invalid = json.dumps(record | {"args": "not a list"}) + "\n"
    log.write_text(invalid, encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        build.read_log(log)
    assert exc.value.__cause__ is None
    assert log.read_text(encoding="utf-8") == invalid
