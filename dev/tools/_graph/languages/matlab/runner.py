# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch MATLAB's native tests in the graph's committed checkout.

This is the MATLAB side of the interface ``core/runner.py`` describes. The driver
``test_graph_matlab_runner.m`` sits beside this module.

Promises:
- Measure the installation selected by the host without starting MATLAB or
  accepting a launcher from project settings.
- Launch the fixed driver with only the selected tracked tests and setup.
- Return evidence only for the requested files, independently named cases,
  and verified runtime, setup, and driver.

Like pytest, this runs the branch's tracked code with your rights; the shared launch code is ``languages/native.py``.
"""

import hashlib
import json
import os
import platform
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath

from .. import native as shared
from .reader import matlab_declarations

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # the driver reports once, at the end of the run

_BRIDGE_PATH = '_graph/languages/matlab/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_graph/languages/matlab/test_graph_matlab_runner.m'  # the fixed driver beside it
_IDENTIFIER = re.compile(r'[A-Za-z][A-Za-z0-9_]*\Z')
_BUILD = re.compile(r'\d+(?:\.\d+){2,3}\Z')
_RELEASE = re.compile(r'R\d{4}[ab]\Z')
_REFUSALS = {'Cairn:NativeDriver': 'MATLAB driver origin differs from the request',
             'Cairn:NativeOrigin': 'MATLAB resolved a foreign test, setup or guarded function',
             'Cairn:NativeSetup': 'MATLAB setup left the acquisition directory'}
_RUNTIME_KEYS = ('matlabroot', 'version', 'release', 'architecture')
_START = ('r = matlabroot; p = split(string(path), pathsep); '
          'path(strjoin(p(startsWith(p, string(r) + filesep)), pathsep)); '
          "addpath(fileparts(getenv('CAIRN_MATLAB_GRAPH_DRIVER')), '-begin'); "
          'test_graph_matlab_runner')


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


def identity(root, *, config):
    """Read installed MATLAB and bridge identity for environment admission."""
    root = Path(root).resolve()
    program = shared.toolchain('CAIRN_MATLAB', _default_launcher, None, root=root, plain=True,
                               check=_check_launcher)
    launcher = Path(program['path'])
    install = Path(*launcher.parts[:-2])  # The installed launcher is at <matlabroot>/bin.
    version_bytes = shared.read(shared.plain_file(install, 'VersionInfo.xml'), 64 * 1024)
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
        **shared.source_hashes(root, config, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH),
    }


def _matlab_name(path):
    parts = PurePosixPath(path).parts
    namespace = [part[1:] for part in parts[:-1] if part.startswith('+')]
    name = [*namespace, PurePosixPath(path).stem]
    if not all(_IDENTIFIER.fullmatch(part) for part in name):
        raise ValueError('MATLAB callable paths must name valid functions or classes')
    return '.'.join(name)


def _file_request(root, tracked, name):
    path, source = shared.committed_file(root, tracked, name)
    declaration = matlab_declarations(source)
    sources = {name: path}
    dependencies = set(declaration.calls)
    for guard in dict.fromkeys(entry.partition('::')[0] for entry in declaration.guards):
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


def _request(root, paths, config, collect_only, runtime):
    shared.check_scope(paths, config, 'matlab')
    commit, tracked, driver_path, setup_path, setup_bytes, verified = shared.acquisition(
        root, config, 'matlab', runtime, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH)
    files = []
    for name in paths:
        item, guarded = _file_request(root, tracked, name)
        files.append(item)
        verified.update(guarded)
    setup = config['plugins']['matlab']['setup']
    request = {
        'protocol': shared.PROTOCOL, 'commit': commit, 'collect_only': collect_only,
        'root': str(root), 'driver': str(driver_path), 'setup': str(setup_path),
        'setup_name': _matlab_name(setup), 'files': files,
    }
    bound = {'driver': {'path': shared.tool_file(config, _DRIVER_PATH), 'sha256': runtime['driver_sha256']},
             'setup': {'path': setup, 'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    return request, bound, tracked, verified


def _rows(file):
    """Turn one driver file entry's outcome flags into the shared case rows."""
    if not isinstance(file['outcomes'], list):
        raise ValueError('invalid MATLAB file report')
    rows = []
    for result in file['outcomes']:
        if not isinstance(result, dict) or set(result) != {'name', 'passed', 'failed', 'incomplete', 'duration'}:
            raise ValueError('invalid MATLAB case outcome')
        flags = [result[key] for key in ('passed', 'failed', 'incomplete')]
        if (any(type(value) is not bool for value in flags) or sum(flags) != 1):
            raise ValueError('invalid MATLAB case outcome')
        rows.append({'file': file['path'], 'case': result['name'],
                     'outcome': ('passed', 'failed', 'incomplete')[flags.index(True)],
                     'seconds': result['duration']})
    return rows


def validate_report(raw, request, identity, runtime):
    """Return normalized evidence only when the report matches the bound request.

    Promises:
    - Match the acquisition, runtime, driver, setup and exact requested files.
    - Require distinct collected cases; a collected case with no outcome counts failed, and collection alone has
      no outcomes.
    - Refuse malformed or foreign reports with ValueError.
    """
    report = shared.load_json(raw)
    if isinstance(report, dict) and set(report) == {'protocol', 'error'} and report['protocol'] == shared.PROTOCOL:
        refusal = report['error']
        if isinstance(refusal, str) and refusal in _REFUSALS:
            raise ValueError(_REFUSALS[refusal])
    names = {'protocol', 'commit', 'collect_only', 'matlabroot', 'version', 'release',
             'architecture', 'driver', 'setup', 'files'}
    if not isinstance(report, dict) or set(report) != names:
        raise ValueError('invalid MATLAB report')
    if (type(report['protocol']) is not int or report['protocol'] != shared.PROTOCOL
            or report['collect_only'] is not request['collect_only']
            or report['driver'] != request['driver'] or report['setup'] != request['setup']):
        raise ValueError('MATLAB report has foreign runtime, driver, setup or acquisition evidence')
    if not isinstance(report['files'], list):
        raise ValueError('invalid MATLAB report')
    files, rows = {}, []
    for file in report['files']:
        if not isinstance(file, dict) or set(file) != {'path', 'origin', 'collected', 'outcomes'}:
            raise ValueError('invalid MATLAB file report')
        if not isinstance(file['path'], str) or file['path'] in files or not isinstance(file['collected'], list):
            raise ValueError('MATLAB reported a foreign or duplicate test file')
        files[file['path']] = {'origin': file['origin'], 'planned': file['collected']}
        rows.extend(_rows(file))
    shaped = {'commit': report['commit'], 'runtime': {key: report[key] for key in _RUNTIME_KEYS},
              'files': files, 'rows': rows, 'error': None}
    if len(files) != len(request['files']):
        raise ValueError('MATLAB did not report exactly the requested files')
    return shared.validate_report(shaped, request, {key: runtime[key] for key in _RUNTIME_KEYS},
                                  identity, runtime, backend='matlab')


def _run_native(folder, request, runtime):
    request_path = folder / 'request.json'
    report_path = folder / 'result.json'
    payload = json.dumps(request, ensure_ascii=False).encode('utf-8')
    if len(payload) > shared.INPUT_LIMIT:
        raise ValueError('MATLAB request exceeds its limit')
    request_path.write_bytes(payload)
    (folder / 'startup.m').write_text('% Use the runner-controlled startup folder.\n', encoding='ascii')
    if os.name != 'nt':
        install = Path(runtime['matlabroot'])
        trusted_rc = shared.plain_file(install, 'bin/.matlab7rc.sh')
        (folder / '.matlab7rc.sh').write_bytes(shared.read(trusted_rc, shared.INPUT_LIMIT))
    env = shared.child_env({'MATLAB_PREFDIR': str(folder / 'preferences'),
                            'CAIRN_MATLAB_GRAPH_DRIVER': request['driver'],
                            'CAIRN_MATLAB_GRAPH_REQUEST': str(request_path),
                            'CAIRN_MATLAB_GRAPH_REPORT': str(report_path)})
    (folder / 'preferences').mkdir()
    code, _output, _ = shared.run_child([runtime['launcher'], '-sd', str(folder), '-batch', _START], env, folder,
                                        {'seconds': 6 * 3600, 'output': 64 << 20})
    if code:
        raise ValueError('MATLAB could not complete the verified request')
    return shared.read(shared.plain_file(folder, report_path.name), shared.REPORT_LIMIT)


def run(root, paths, *, config, collect_only=False, **options):
    """Collect or execute exact tracked MATLAB files; return ``(status, verified evidence)``.

    The status is 1 when any case failed and 0 otherwise. Options the driver has no use for are ignored.
    """
    root = Path(root).resolve()
    paths = tuple(paths)
    runtime = identity(root, config=config)
    request, bound, tracked, verified = _request(root, paths, config, collect_only, runtime)
    with tempfile.TemporaryDirectory(prefix='cairn-matlab-') as directory:
        raw = _run_native(Path(directory).resolve(), request, runtime)
        evidence = validate_report(raw, request, bound, runtime)
    shared.check_after(root, request['commit'], tracked, verified, lambda: identity(root, config=config), runtime)
    return shared.failed(evidence), evidence


def fold(root, paths, status, raw, *, config, **options):
    """Return the per-file rows of a verified MATLAB report: one case's pass is one test's pass."""
    return shared.fold(raw)


def collect(release, candidate, raw, paths, *, config):
    """Return the release acquisition's exact case ids (``graph_release.collect_native``)."""
    return shared.collect(release, candidate, raw, paths, config=config)


def receipts(release, candidate, raw, paths, expected, origin, *, config):
    """Admit the release receipts of a MATLAB run (``graph_release.native_receipts``)."""
    return shared.receipts(release, candidate, raw, paths, expected, origin, config=config)
