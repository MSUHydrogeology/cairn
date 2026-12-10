# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch MATLAB's native tests in the graph's committed checkout.

This is the MATLAB row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners
share. The driver ``test_graph_matlab_runner.m`` sits beside this module. MATLAB keeps one child for every file
(its start-up is slow), a JSON report and a request file, and it runs on Linux and Windows and collects for release.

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
import math
import os
import platform
import re
import sys
from pathlib import Path, PurePosixPath

from .. import interpreted
from .. import native as shared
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


def facts(root, config, program):
    """Read the installation's ``VersionInfo.xml`` (the identity's MATLAB fields).

    Promises:
    - Return the launcher, MATLAB root, build, release, architecture and the
      SHA-256 of the launcher and of ``VersionInfo.xml``.
    - Follow a link to the version file (MATLAB follows links in its install).
    - Raise ``ValueError`` for a version file that is unreadable, holds a null
      byte or a DOCTYPE or ENTITY declaration, does not name exactly one build and
      release, or has values of an unexpected form.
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


def _shape(raw, request):
    """Return the report dictionary of MATLAB's JSON report, or refuse it.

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
    if len(files) != len(request['files']):
        raise ValueError('MATLAB did not report exactly the requested files')
    return {'commit': report['commit'], 'runtime': {key: report[key] for key in _RUNTIME_KEYS},
            'files': files, 'rows': rows, 'error': None}


def _execute(unit):
    """Build the request file, run MATLAB once for every file and return the JSON report bytes."""
    launch, runtime, folder = unit.launch, unit.launch.runtime, unit.folder
    items = []
    for name in launch.paths:
        item, guarded = _file_request(launch.root, launch.tracked, name)
        items.append(item)
        launch.verified.update(guarded)
    setup = launch.config['plugins']['matlab']['setup']
    request = {
        'protocol': shared.PROTOCOL, 'commit': launch.commit, 'collect_only': launch.collect_only,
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
    env = interpreted.scratch_env(unit, {'MATLAB_PREFDIR': str(folder / 'preferences'),
                                         'CAIRN_MATLAB_GRAPH_DRIVER': request['driver'],
                                         'CAIRN_MATLAB_GRAPH_REQUEST': str(request_path),
                                         'CAIRN_MATLAB_GRAPH_REPORT': str(report_path)})
    (folder / 'preferences').mkdir()
    interpreted.run_unit(ROW, unit, [runtime['launcher'], '-sd', str(folder), '-batch', _START], env)
    return shared.read(shared.plain_file(folder, report_path.name), shared.REPORT_LIMIT)


ROW = interpreted.Row(
    'matlab', 'MATLAB', 'CAIRN_MATLAB', _default_launcher, None, _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {key: runtime[key] for key in _RUNTIME_KEYS}, limits=_LIMITS,
    plain=True, check=_check_launcher, refuse_host=False, refuse_collect=False, one_child=True,
    identity_facts=facts, execute=_execute, shape=_shape)

globals().update(interpreted.interface(ROW))


_MATLAB_BRIDGE = 'dev/tools/_test_graph/languages/matlab/runner.py'
_MATLAB_DRIVER = 'dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m'
_NATIVE_LAYER = 'dev/tools/_test_graph/languages/native.py'
_INTERPRETED_LAYER = 'dev/tools/_test_graph/languages/interpreted.py'
_MATLAB_HASHES = ('launcher_sha256', 'version_sha256', 'bridge_sha256', 'driver_sha256', 'native_sha256',
                  'interpreted_sha256')


def provenance(candidate, head, runtime, driver, setup):
    """Require bounded runtime fields and bind the adapter, driver and setup to Git.

    Promises:
    - Refuse an invalid runtime identity or evidence that differs from the committed inputs.
    """
    from ...core.release import committed_source_digest

    if (not isinstance(runtime, dict)
            or set(runtime) != {'version', 'release', 'architecture', *_MATLAB_HASHES}
            or not isinstance(runtime['version'], str)
            or not re.fullmatch(r'[0-9]{1,8}(?:\.[0-9]{1,8}){2,5}', runtime['version'])
            or not isinstance(runtime['release'], str)
            or not re.fullmatch(r'R[0-9]{4}[ab]', runtime['release'])
            or runtime['architecture'] not in ('maca64', 'maci64')
            or not all(isinstance(runtime[k], str) and re.fullmatch(r'[0-9a-f]{64}', runtime[k])
                       for k in _MATLAB_HASHES)):
        raise ValueError('the native runtime identity is unverified')
    if (not candidate.matlab_setup or
            runtime['bridge_sha256'] != committed_source_digest(candidate.root, head, _MATLAB_BRIDGE)
            or runtime['driver_sha256'] != committed_source_digest(candidate.root, head, _MATLAB_DRIVER)
            or runtime['native_sha256'] != committed_source_digest(candidate.root, head, _NATIVE_LAYER)
            or runtime['interpreted_sha256'] != committed_source_digest(candidate.root, head, _INTERPRETED_LAYER)
            or driver != {'path': _MATLAB_DRIVER, 'sha256': runtime['driver_sha256']}
            or setup != {'path': candidate.matlab_setup,
                         'sha256': committed_source_digest(candidate.root, head, candidate.matlab_setup)}):
        raise ValueError('the native evidence does not match the committed driver and setup')


def _matlab_collection(candidate, raw, paths, config):
    if (not paths or not paths <= candidate.matlab_files
            or not isinstance(raw, dict)
            or set(raw) != {'backend', 'runtime', 'driver', 'setup', 'files'}
            or raw['backend'] != 'matlab' or not isinstance(raw['files'], dict)
            or set(raw['files']) != paths):
        raise ValueError('the MATLAB report does not match the requested roster files')
    for module, relative in ((sys.modules[__name__], _MATLAB_BRIDGE), (shared, _NATIVE_LAYER),
                             (interpreted, _INTERPRETED_LAYER)):
        if Path(module.__file__).resolve() != (candidate.root / relative).resolve():
            raise ValueError(f'the required release reader has a foreign origin: {relative}')
    runtime = identity(candidate.root, config=config)
    if not isinstance(raw['runtime'], dict) or raw['runtime'] != runtime:
        raise ValueError('the MATLAB report has a foreign runtime identity')
    capped_runtime = {key: value for key, value in runtime.items() if key not in ('launcher', 'matlabroot')}
    provenance(candidate, candidate.head, capped_runtime, raw['driver'], raw['setup'])
    grouped = {}
    for path in sorted(paths):
        details = raw['files'][path]
        cases = details.get('collected') if isinstance(details, dict) else None
        if (not isinstance(details, dict) or set(details) != {'collected', 'outcomes'}
                or not isinstance(cases, list) or not cases or len(cases) > 10000
                or not all(isinstance(case, str) and case and len(case) <= 2048
                           and case.isprintable() and not case.isspace() and '::' not in case for case in cases)
                or len(set(cases)) != len(cases)):
            raise ValueError('the MATLAB report has empty or ambiguous collection')
        grouped[path] = [f'{path}::{case}' for case in cases]
    return grouped, capped_runtime


def collect_native(candidate, raw, paths, *, config):
    """Independently check where a native collection came from and which files it covers.

    Promises:
    - Return case IDs only for the requested MATLAB files after provenance validation.
    - Refuse collection reports that include execution outcomes.
    """
    grouped, _runtime = _matlab_collection(candidate, raw, paths, config)
    if any(raw['files'][path].get('outcomes') != {} for path in paths):
        raise ValueError('independent MATLAB collection returned execution outcomes')
    return grouped


def native_passed(outcome):
    """Check whether one complete MATLAB outcome passed.

    Promises:
    - Return true only for a complete passing outcome with a finite nonnegative duration.
    """
    if not isinstance(outcome, dict) or set(outcome) != {'passed', 'failed', 'incomplete', 'duration'}:
        return False
    duration = outcome['duration']
    return (outcome['passed'] is True and outcome['failed'] is False
            and outcome['incomplete'] is False and type(duration) in (int, float)
            and 0 <= duration < math.inf)


def native_receipts(candidate, raw, paths, expected, origin, *, config):
    """Admit native receipts only when independent case IDs match complete passed outcomes.

    Promises:
    - Refuse a runtime collection that differs from the independent case IDs.
    - Return receipts only for files with complete passing outcomes and verified provenance.
    """
    grouped, runtime = _matlab_collection(candidate, raw, paths, config)
    if any(set(grouped.get(path, ())) != set(nodes) for path, nodes in expected.items()):
        raise ValueError('MATLAB runtime collection differs from the independent collection')
    native_origin = {key: value for key, value in origin.items() if key != 'pytest'}
    native_origin['backend'] = 'matlab'
    from ...core.release import origin_tests

    tested = origin_tests(candidate.root, candidate.head)
    accepted = {}
    for path, nodes in expected.items():
        outcomes = raw['files'][path].get('outcomes')
        cases = raw['files'][path]['collected']
        if (not isinstance(outcomes, dict) or set(outcomes) != set(cases)
                or not all(native_passed(outcomes[case]) for case in cases)):
            continue
        accepted[path] = {
            'nodes': nodes, 'phases': {f'{path}::{case}': outcomes[case] for case in cases},
            'skips': {}, 'origin': native_origin, 'test': tested.get(path),
            'runtime': {'backend': 'matlab', 'callable': path, 'identity': runtime,
                        'driver': raw['driver'], 'setup': raw['setup']},
        }
    return accepted


def collect(candidate, raw, paths, *, config):
    """Collect exact MATLAB case IDs for release evidence.

    Promises:
    - Admit only a verified independent MATLAB collection for the requested paths.
    """
    return collect_native(candidate, raw, set(paths), config=config)


def receipts(candidate, raw, paths, expected, origin, *, config):
    """Admit MATLAB release receipts for independently collected cases.

    Promises:
    - Require complete passing outcomes and matching independent case IDs.
    """
    return native_receipts(candidate, raw, set(paths), expected, origin, config=config)
