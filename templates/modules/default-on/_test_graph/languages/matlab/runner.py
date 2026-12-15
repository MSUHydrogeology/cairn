# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch MATLAB's native tests in the graph's committed checkout.

This is the MATLAB row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners
share. The driver ``test_graph_matlab_runner.m`` sits beside this module. MATLAB keeps one child for every file
(its start-up is slow), a JSON report and a request file, and it runs on Linux and Windows.

Promises:
- Measure the installation selected by the host without starting MATLAB or
  accepting a launcher from project settings.
- Launch the fixed driver with only the selected tracked tests and setup.
- Bind and supply the project Python when the MATLAB table names one.
- Return evidence only for the requested files, independently named cases,
  and verified runtime, setup, and driver.
- Count a case flagged both Failed and Incomplete as failed. Refuse other combinations with multiple flags.
- Save an incomplete case's assumption diagnostic as its skip reason, at the test file's line the driver recorded.

Like pytest, this runs the branch's tracked code with your rights; the shared launch code is ``languages/launch.py``.
"""

import hashlib
import json
import os
import platform
import re
import sys
from pathlib import Path, PurePosixPath

from ...core import formats, process
from .. import interpreted
from .. import launch as shared
from .reader import matlab_declarations

_BRIDGE_PATH = '_test_graph/languages/matlab/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_test_graph/languages/matlab/test_graph_matlab_runner.m'  # the fixed driver beside it
_IDENTIFIER = re.compile(r'[A-Za-z][A-Za-z0-9_]*\Z')
_BUILD = re.compile(r'\d+(?:\.\d+){2,3}\Z')
_RELEASE = re.compile(r'R\d{4}[ab]\Z')
_REFUSALS = {'Cairn:NativeDriver': 'MATLAB driver origin differs from the request',
             'Cairn:NativeOrigin': 'MATLAB resolved a foreign test, setup or guarded function',
             'Cairn:NativeSetup': 'MATLAB setup left the acquisition directory'}
_LIMITS = {'seconds': 6 * 3600, 'output': 64 << 20}
_RUNTIME_KEYS = ('matlabroot', 'version', 'release', 'architecture')
_START = ('r = matlabroot; p = split(string(path), pathsep); '
          'path(strjoin(p(startsWith(p, string(r) + filesep)), pathsep)); '
          "addpath(fileparts(getenv('CAIRN_MATLAB_GRAPH_DRIVER')), '-begin'); "
          'test_graph_matlab_runner')

program_keys = frozenset({'python'})
uses_guard_globs = True


def project_inputs(entry):
    """Name the tracked Python executable that affects MATLAB test results.

    Promises:
    - Return the checkout-relative executable path when configured, or an empty set.
    """
    value = entry.get('python', '')
    return {value} if '/' in value and not os.path.isabs(value) else set()


def _default_launcher():
    if sys.platform == 'darwin':
        candidates = sorted(Path('/Applications').glob('MATLAB_R[0-9][0-9][0-9][0-9][ab].app/bin/matlab'))
        if candidates:
            return str(candidates[-1])
    return None


def _check_launcher(path):
    launcher_name = 'matlab.exe' if os.name == 'nt' else 'matlab'
    if path.name != launcher_name or path.parent.name != 'bin':
        raise ValueError('CAIRN_MATLAB must name an absolute installed MATLAB launcher')


def _architecture():
    if sys.platform == 'darwin':
        return {'arm64': 'maca64', 'x86_64': 'maci64'}.get(platform.machine())
    if sys.platform.startswith('linux') and platform.machine() == 'x86_64':
        return 'glnxa64'
    if os.name == 'nt' and platform.machine().lower() in ('amd64', 'x86_64'):
        return 'win64'
    return None


def _project_python(root, config):
    entry = config.get('plugins', {}).get('matlab', {})
    return interpreted.python_program({**entry, 'environment_root': config.get('environment_root')}, root, 'python')


def facts(root, config, program):
    """Read the installation's ``VersionInfo.xml`` (the identity's MATLAB fields).

    Promises:
    - Return the launcher, MATLAB root, build, release, architecture and the
      SHA-256 of the launcher and of ``VersionInfo.xml``.
    - Follow a link to the version file (MATLAB follows links in its install).
    - Raise ``ValueError`` for a version file that is unreadable, holds a null
      byte or a DOCTYPE or ENTITY declaration, does not name exactly one build and
      release, or has values of an unexpected form.
    - Bind the configured project Python without executing it.
    """
    launcher = Path(program['path'])
    install = Path(*launcher.parts[:-2])  # The installed launcher is at <matlabroot>/bin.
    version_bytes = shared.read(install / 'VersionInfo.xml', 64 * 1024, follow_links=True)  # MATLAB follows links in its install
    if b'\x00' in version_bytes or re.search(rb'<!(?:DOCTYPE|ENTITY)\b', version_bytes, re.I):
        raise ValueError('MATLAB installation version contains an unexpected declaration')
    try:
        version_text = version_bytes.decode('utf-8')
    except UnicodeDecodeError as error:
        raise ValueError('MATLAB installation version could not be read') from error
    version_text = re.sub(r'<!--.*?-->', '', version_text, flags=re.S)
    builds = re.findall(r'<version>([^<>]+)</version>', version_text)
    releases = re.findall(r'<release>([^<>]+)</release>', version_text)
    if len(builds) != 1 or len(releases) != 1:
        raise ValueError('MATLAB installation version could not be read')
    build = builds[0].strip()
    release = releases[0].strip()
    architecture = _architecture()
    if not (_BUILD.fullmatch(build) and _RELEASE.fullmatch(release) and architecture):
        raise ValueError('MATLAB installation identity is unavailable')
    return {
        'launcher': str(launcher), 'matlabroot': str(install), 'version': build,
        'release': release, 'architecture': architecture,
        'launcher_sha256': program['sha256'],
        'version_sha256': hashlib.sha256(version_bytes).hexdigest(),
        **interpreted.project_facts(_project_python(root, config)),
    }


def _matlab_name(path):
    parts = PurePosixPath(path).parts
    namespace = [part[1:] for part in parts[:-1] if part.startswith('+')]
    name = [*namespace, PurePosixPath(path).stem]
    if not all(_IDENTIFIER.fullmatch(part) for part in name):
        raise ValueError('MATLAB callable paths must name valid functions or classes')
    return '.'.join(name)


def _file_request(root, tracked, name, guard_globs=None):
    path, source = shared.committed_file(root, tracked, name)
    declaration = matlab_declarations(source)
    sources = {name: path}
    dependencies = set(declaration.calls)
    guards = {}
    for entry in declaration.guards:
        if '*' in entry:
            if guard_globs is None or entry not in guard_globs:
                raise ValueError(f'MATLAB guard {entry!r} has no graph resolution')
            guards.update(dict.fromkeys(guard_globs[entry]))
        else:
            guards[entry.partition('::')[0]] = None
    for guard in guards:
        if guard == name:
            continue
        if not guard.endswith('.m'):
            tracked_entry = tracked.get(guard)
            if tracked_entry is None or tracked_entry[1] is not None:
                raise ValueError('MATLAB guard points outside the tracked inputs')
            shared.plain_file(root, guard)
            continue
        sources[guard], raw = shared.committed_file(root, tracked, guard)
        dependencies.update(matlab_declarations(raw).calls)
    for dependency in sorted(dependencies.difference(sources)):
        if not dependency.endswith('.m'):
            continue  # The graph independently verifies other-language promise owners.
        sources[dependency], _ = shared.committed_file(root, tracked, dependency)
    folders = {candidate.parent for candidate in sources.values() if candidate.parent.name != 'private'}
    bindings = []
    for dependency, candidate in sources.items():
        if dependency == name:
            continue
        if candidate.parent.name == 'private':
            # MATLAB resolves private functions lexically in the owning folder.
            if Path(*candidate.parts[:-2]) not in folders:
                raise ValueError('MATLAB private guard has no declared caller in its owning folder')
        else:
            bindings.append({'name': _matlab_name(dependency), 'absolute': str(candidate)})
    return {'path': name, 'absolute': str(path), 'name': _matlab_name(name),
            'bindings': bindings}, sources


def _rows(file, skips):
    """Turn one driver file entry's flags into case rows, giving Failed precedence over Incomplete.

    An incomplete case's ``reason`` and ``line`` (0: none) join ``skips``.
    """
    if not isinstance(file['outcomes'], list):
        raise ValueError('invalid MATLAB file report')
    rows = []
    for result in file['outcomes']:
        if (not isinstance(result, dict)
                or set(result) != {'name', 'passed', 'failed', 'incomplete', 'duration', 'reason', 'line'}
                or not isinstance(result['reason'], str) or type(result['line']) is not int or result['line'] < 0):
            raise ValueError('invalid MATLAB case outcome')
        flags = tuple(result[key] for key in ('passed', 'failed', 'incomplete'))
        passed, failed, incomplete = flags
        if (any(type(value) is not bool for value in flags) or not any(flags)
                or (passed and (failed or incomplete))):
            raise ValueError(f"MATLAB's result and Cairn's reader disagree for {file['path']!r} case "
                             f"{result['name']!r} (Passed={passed!r}, Failed={failed!r}, Incomplete={incomplete!r}). "
                             "Report these flags to Cairn.")
        rows.append({'file': file['path'], 'case': result['name'],
                     'outcome': 'failed' if failed else 'incomplete' if incomplete else 'passed',
                     'seconds': result['duration']})
        if incomplete and not failed:
            skips.append({'file': file['path'], 'case': result['name'], 'kind': 'skipped',
                          'reason': shared.plain_reason(result['reason']),
                          'where': str(result['line']) if result['line'] else '-'})
    return rows


def _shape(raw, request):
    """Return the report dictionary of MATLAB's JSON report, or refuse it.

    Promises:
    - Match the acquisition, runtime, driver, setup and exact requested files.
    - Require distinct collected cases; a collected case with no outcome counts failed.
    - Refuse malformed or foreign reports with ValueError.
    """
    report = formats.load_json(raw, process.REPORT_LIMIT)
    if isinstance(report, dict) and set(report) == {'protocol', 'error'} and report['protocol'] == shared.PROTOCOL:
        refusal = report['error']
        if isinstance(refusal, str) and refusal in _REFUSALS:
            raise ValueError(_REFUSALS[refusal])
    names = {'protocol', 'commit', 'matlabroot', 'version', 'release',
             'architecture', 'driver', 'setup', 'files'}
    if not isinstance(report, dict) or set(report) != names:
        raise ValueError('invalid MATLAB report')
    if (type(report['protocol']) is not int or report['protocol'] != shared.PROTOCOL
            or report['driver'] != request['driver'] or report['setup'] != request['setup']):
        raise ValueError('MATLAB report has foreign runtime, driver, setup or acquisition evidence')
    if not isinstance(report['files'], list):
        raise ValueError('invalid MATLAB report')
    files, rows, skips = {}, [], []
    for file in report['files']:
        if not isinstance(file, dict) or set(file) != {'path', 'origin', 'collected', 'outcomes'}:
            raise ValueError('invalid MATLAB file report')
        if not isinstance(file['path'], str) or file['path'] in files or not isinstance(file['collected'], list):
            raise ValueError('MATLAB reported a foreign or duplicate test file')
        files[file['path']] = {'origin': file['origin'], 'planned': file['collected']}
        rows.extend(_rows(file, skips))
    if len(files) != len(request['files']):
        raise ValueError('MATLAB did not report exactly the requested files')
    return {'commit': report['commit'], 'runtime': {key: report[key] for key in _RUNTIME_KEYS},
            'files': files, 'rows': rows, 'skips': skips, 'error': None}


def _execute(unit):
    """Build the request file, run MATLAB once for every file and return the JSON report bytes."""
    launch, runtime, folder = unit.launch, unit.launch.runtime, unit.folder
    items = []
    for name in launch.paths:
        item, guarded = _file_request(launch.root, launch.tracked, name, unit.options.get('guard_globs'))
        items.append(item)
        launch.verified.update(guarded)
    setup = launch.config['plugins']['matlab']['setup']
    request = {
        'protocol': shared.PROTOCOL, 'commit': launch.commit,
        'root': str(launch.root), 'driver': str(launch.driver_path), 'setup': str(launch.setup_path),
        'setup_name': _matlab_name(setup), 'files': items,
    }
    request_path = folder / 'request.json'
    report_path = folder / 'result.json'
    payload = json.dumps(request, ensure_ascii=False).encode('utf-8')
    if len(payload) > shared.INPUT_LIMIT:
        raise ValueError('MATLAB request exceeds its limit')
    request_path.write_bytes(payload)
    (folder / 'startup.m').write_text('% Use the runner-controlled startup folder.\n', encoding='ascii')
    if os.name != 'nt':
        install = Path(runtime['matlabroot'])
        (folder / '.matlab7rc.sh').write_bytes(shared.read(install / 'bin/.matlab7rc.sh', shared.INPUT_LIMIT, follow_links=True))
    extra = {'MATLAB_PREFDIR': str(folder / 'preferences'),
             'CAIRN_MATLAB_GRAPH_DRIVER': request['driver'],
             'CAIRN_MATLAB_GRAPH_REQUEST': str(request_path),
             'CAIRN_MATLAB_GRAPH_REPORT': str(report_path)}
    project = _project_python(launch.root, launch.config)
    if interpreted.project_facts(project).get('project_python') != runtime.get('project_python'):
        raise ValueError('project Python changed after acquisition')
    if project is not None:
        extra['CAIRN_PYTHON'] = str(project['path'])
    env = interpreted.scratch_env(unit, extra)
    (folder / 'preferences').mkdir()
    interpreted.run_unit(ROW, unit, [runtime['launcher'], '-sd', str(folder), '-batch', _START], env)
    return shared.read(shared.plain_file(folder, report_path.name), process.REPORT_LIMIT)


ROW = interpreted.Row(
    'matlab', 'MATLAB', 'CAIRN_MATLAB', _default_launcher, None, _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {key: runtime[key] for key in _RUNTIME_KEYS}, limits=_LIMITS,
    plain=True, check=_check_launcher, recorded='matlab', one_child=True,
    identity_facts=facts, execute=_execute, shape=_shape)

globals().update(interpreted.interface(ROW))
