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
"""

import hashlib
import json
import math
import os
import platform
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from ...core import plugins as test_graph_plugins, select
from ...core.store import classify_file
from .reader import matlab_declarations

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # the driver reports once, at the end of the run

_BRIDGE_PATH = '_graph/languages/matlab/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_graph/languages/matlab/test_graph_matlab_runner.m'  # the fixed driver beside it
_PROTOCOL = 1
_INPUT_LIMIT = 2 * 1024 * 1024
_REPORT_LIMIT = 64 * 1024 * 1024
_FILE_LIMIT = 20_000
_IDENTIFIER = re.compile(r'[A-Za-z][A-Za-z0-9_]*\Z')
_BUILD = re.compile(r'\d+(?:\.\d+){2,3}\Z')
_RELEASE = re.compile(r'R\d{4}[ab]\Z')
_REFUSALS = {'Cairn:NativeDriver': 'MATLAB driver origin differs from the request',
             'Cairn:NativeOrigin': 'MATLAB resolved a foreign test, setup or guarded function',
             'Cairn:NativeSetup': 'MATLAB setup left the acquisition directory'}
_HOST_ENV = {'HOME', 'USERPROFILE', 'USER', 'LOGNAME', 'SystemRoot', 'WINDIR',
             'TMPDIR', 'TMP', 'TEMP', 'LANG', 'LC_ALL', 'LC_CTYPE',
             'LM_LICENSE_FILE', 'MLM_LICENSE_FILE'}
_START = ('r = matlabroot; p = split(string(path), pathsep); '
          'path(strjoin(p(startsWith(p, string(r) + filesep)), pathsep)); '
          "addpath(fileparts(getenv('CAIRN_MATLAB_GRAPH_DRIVER')), '-begin'); "
          'test_graph_matlab_runner')


def _plain_file(root, name):
    """Find a regular file through plain paths beneath a physical directory."""
    if not isinstance(name, str) or not name.isprintable() or '\\' in name or ':' in name:
        raise ValueError('invalid MATLAB input path')
    parts = name.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise ValueError('invalid MATLAB input path')
    path = root.joinpath(*parts)
    try:
        if path.resolve(strict=True) == path and not any(
                root.joinpath(*parts[:index]).is_junction() for index in range(1, len(parts) + 1)
        ) and stat.S_ISREG(path.lstat().st_mode):
            return path
    except (OSError, RuntimeError):
        pass
    raise ValueError('MATLAB input is missing or is not a plain file')


def _read(path, limit):
    """Read bounded bytes from one regular file without following its last link."""
    try:
        if path.is_symlink() or path.is_junction():
            raise ValueError('MATLAB input is linked')
        with open(path, 'rb', opener=_plain_open) as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise ValueError('MATLAB input or report exceeds its limit')
            data = handle.read(limit + 1)
        if len(data) > limit or not os.path.samestat(info, path.lstat()):
            raise ValueError('MATLAB input or report changed during the read')
        return data
    except OSError as error:
        raise ValueError('MATLAB input or report could not be read') from error


def _plain_open(path, flags):
    return os.open(path, flags | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))


def _launcher(root):
    value = os.environ.get('CAIRN_MATLAB')
    if value is None and sys.platform == 'darwin':
        candidates = sorted(Path('/Applications').glob('MATLAB_R[0-9][0-9][0-9][0-9][ab].app/bin/matlab'))
        if candidates:
            value = str(candidates[-1])
    if not value:
        raise ValueError('MATLAB is unavailable: set CAIRN_MATLAB to the installed launcher')
    path = Path(value)
    launcher_name = 'matlab.exe' if os.name == 'nt' else 'matlab'
    if not path.is_absolute() or path.name != launcher_name or path.parent.name != 'bin':
        raise ValueError('CAIRN_MATLAB must name an absolute installed MATLAB launcher')
    try:
        if path.is_relative_to(root) or path.resolve(strict=True) != path or not os.access(path, os.X_OK):
            raise ValueError('MATLAB launcher must be a plain executable outside the checkout')
    except (OSError, RuntimeError) as error:
        raise ValueError('MATLAB launcher is unavailable') from error
    return path


def _architecture():
    if sys.platform == 'darwin':
        return {'arm64': 'maca64', 'x86_64': 'maci64'}.get(platform.machine())
    if sys.platform.startswith('linux') and platform.machine() == 'x86_64':
        return 'glnxa64'
    if os.name == 'nt' and platform.machine().lower() in ('amd64', 'x86_64'):
        return 'win64'
    return None


def _tool_file(config, name):
    return '/'.join(part for part in (config['toolFolder'], name) if part)


def identity(root, *, config):
    """Read installed MATLAB and bridge identity for environment admission."""
    root = Path(root).resolve()
    launcher = _launcher(root)
    if launcher.is_relative_to(Path(config.get('root', root)).resolve()):
        raise ValueError('MATLAB launcher must be outside the requesting checkout')
    install = Path(*launcher.parts[:-2])  # The installed launcher is at <matlabroot>/bin.
    version_bytes = _read(_plain_file(install, 'VersionInfo.xml'), 64 * 1024)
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
        'launcher_sha256': hashlib.sha256(_read(launcher, _INPUT_LIMIT)).hexdigest(),
        'version_sha256': hashlib.sha256(version_bytes).hexdigest(),
        'bridge_sha256': hashlib.sha256(_read(
            _plain_file(root, _tool_file(config, _BRIDGE_PATH)), _INPUT_LIMIT)).hexdigest(),
        'driver_sha256': hashlib.sha256(_read(
            _plain_file(root, _tool_file(config, _DRIVER_PATH)), _INPUT_LIMIT)).hexdigest(),
    }


def _committed_file(root, tracked, name):
    entry = tracked.get(name)
    if entry is None or entry[1] is not None:
        raise ValueError('MATLAB input is not a tracked plain file')
    path = _plain_file(root, name)
    data = _read(path, _INPUT_LIMIT)
    digest = select._blob_digest(len(data))
    digest.update(data)
    if digest.hexdigest() != entry[0]:
        raise ValueError('MATLAB input differs from the acquisition commit')
    return path, data


def _matlab_name(path):
    parts = PurePosixPath(path).parts
    namespace = [part[1:] for part in parts[:-1] if part.startswith('+')]
    name = [*namespace, PurePosixPath(path).stem]
    if not all(_IDENTIFIER.fullmatch(part) for part in name):
        raise ValueError('MATLAB callable paths must name valid functions or classes')
    return '.'.join(name)


def _file_request(root, tracked, name):
    path, source = _committed_file(root, tracked, name)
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
            _plain_file(root, guard)
            continue
        sources[guard], raw = _committed_file(root, tracked, guard)
        dependencies.update(matlab_declarations(raw).calls)
    for dependency in sorted(dependencies.difference(sources)):
        if not dependency.endswith('.m'):
            continue  # The graph independently verifies other-language promise owners.
        sources[dependency], _ = _committed_file(root, tracked, dependency)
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
    if not paths or len(paths) > _FILE_LIMIT or len(set(paths)) != len(paths):
        raise ValueError('MATLAB requires a bounded batch of distinct files')
    commit = select._verify_revision(root, 'HEAD', local=True)
    if commit is None:
        raise ValueError('MATLAB requires a committed checkout')
    tracked = select._list_revision(root, commit, exact=True, local=True)
    scope = config['plugins']['matlab']['tests'].rstrip('/') + '/'
    setup = config['plugins']['matlab']['setup']
    driver = _tool_file(config, _DRIVER_PATH)
    driver_path, driver_bytes = _committed_file(root, tracked, driver)
    setup_path, setup_bytes = _committed_file(root, tracked, setup)
    bridge = _tool_file(config, _BRIDGE_PATH)
    _, bridge_bytes = _committed_file(root, tracked, bridge)
    if (hashlib.sha256(driver_bytes).hexdigest() != runtime['driver_sha256']
            or hashlib.sha256(bridge_bytes).hexdigest() != runtime['bridge_sha256']):
        raise ValueError('MATLAB bridge differs from its measured identity')
    files = []
    verified = {driver, setup, bridge}
    for name in paths:
        if (not isinstance(name, str) or test_graph_plugins.test_plugin(
                name, config.get('testsPrefix', scope), config['plugins']) != 'matlab'):
            raise ValueError('MATLAB test lies outside its configured scope')
        item, guarded = _file_request(root, tracked, name)
        files.append(item)
        verified.update(guarded)
    request = {
        'protocol': _PROTOCOL, 'commit': commit, 'collect_only': collect_only,
        'root': str(root), 'driver': str(driver_path), 'setup': str(setup_path),
        'setup_name': _matlab_name(setup), 'files': files,
    }
    identity = {'driver': {'path': driver, 'sha256': runtime['driver_sha256']},
                'setup': {'path': setup, 'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    return request, identity, tracked, verified


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate MATLAB report key')
        result[key] = value
    return result


def _constant(_):
    raise ValueError('invalid MATLAB report constant')


def _outcome(row):
    if not isinstance(row, dict) or set(row) != {'name', 'passed', 'failed', 'incomplete', 'duration'}:
        raise ValueError('invalid MATLAB case outcome')
    flags = [row[key] for key in ('passed', 'failed', 'incomplete')]
    duration = row['duration']
    if (any(type(value) is not bool for value in flags) or not any(flags)
            or (flags[0] and any(flags[1:])) or type(duration) not in (int, float)
            or not 0 <= duration <= sys.float_info.max or not math.isfinite(duration)):
        raise ValueError('invalid MATLAB case outcome')
    return {key: row[key] for key in ('passed', 'failed', 'incomplete', 'duration')}


def _files(rows, request):
    by_name = {row['path']: row for row in request['files']}
    files = {}
    if not isinstance(rows, list) or len(rows) != len(by_name):
        raise ValueError('MATLAB did not report exactly the requested files')
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'origin', 'collected', 'outcomes'}:
            raise ValueError('invalid MATLAB file report')
        name, collected = row['path'], row['collected']
        if (not isinstance(name, str) or name not in by_name or name in files
                or row['origin'] != by_name[name]['absolute']):
            raise ValueError('MATLAB reported a foreign or duplicate test file')
        if (not isinstance(collected, list) or not collected
                or any(not isinstance(case, str) or not case.isprintable() or case.isspace()
                       or not case or len(case) > 2048 or '::' in case for case in collected)
                or len(collected) != len(set(collected))):
            raise ValueError('MATLAB did not collect distinct cases for each requested file')
        results = row['outcomes']
        if not isinstance(results, list) or len(results) != (0 if request['collect_only'] else len(collected)):
            raise ValueError('MATLAB did not return exactly the collected case outcomes')
        remaining = set(collected)
        outcomes = {}
        for result in results:
            outcome = _outcome(result)
            case = result['name']
            if not isinstance(case, str) or case not in remaining:
                raise ValueError('MATLAB returned a duplicate or foreign case outcome')
            remaining.remove(case)
            outcomes[case] = outcome
        files[name] = {'collected': collected, 'outcomes': outcomes}
    return files


def validate_report(raw, request, identity, runtime):
    """Return normalized evidence only when the report matches the bound request.

    Promises:
    - Match the acquisition, runtime, driver, setup and exact requested files.
    - Require distinct collected cases and exactly one outcome per case for
      execution, or no outcomes for collection alone.
    - Refuse malformed or foreign reports with ValueError.
    """
    if not isinstance(raw, bytes) or len(raw) > _REPORT_LIMIT:
        raise ValueError('MATLAB report exceeds its limit or is not bytes')
    try:
        report = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_pairs, parse_constant=_constant)
    except (ValueError, RecursionError) as error:
        raise ValueError('invalid MATLAB report') from error
    if isinstance(report, dict) and set(report) == {'protocol', 'error'} and report['protocol'] == _PROTOCOL:
        refusal = report['error']
        if isinstance(refusal, str) and refusal in _REFUSALS:
            raise ValueError(_REFUSALS[refusal])
    names = {'protocol', 'commit', 'collect_only', 'matlabroot', 'version', 'release',
             'architecture', 'driver', 'setup', 'files'}
    if not isinstance(report, dict) or set(report) != names:
        raise ValueError('invalid MATLAB report')
    if (type(report['protocol']) is not int or report['protocol'] != _PROTOCOL
            or report['commit'] != request['commit'] or report['collect_only'] is not request['collect_only']
            or report['driver'] != request['driver'] or report['setup'] != request['setup']
            or any(report[key] != runtime[key] for key in ('matlabroot', 'version', 'release', 'architecture'))):
        raise ValueError('MATLAB report has foreign runtime, driver, setup or acquisition evidence')
    return {'backend': 'matlab', 'runtime': runtime, **identity, 'files': _files(report['files'], request)}


def _run_native(folder, request, runtime):
    request_path = folder / 'request.json'
    report_path = folder / 'result.json'
    payload = json.dumps(request, ensure_ascii=False).encode('utf-8')
    if len(payload) > _INPUT_LIMIT:
        raise ValueError('MATLAB request exceeds its limit')
    request_path.write_bytes(payload)
    (folder / 'startup.m').write_text('% Use the runner-controlled startup folder.\n', encoding='ascii')
    if os.name != 'nt':
        install = Path(runtime['matlabroot'])
        trusted_rc = _plain_file(install, 'bin/.matlab7rc.sh')
        (folder / '.matlab7rc.sh').write_bytes(_read(trusted_rc, _INPUT_LIMIT))
    env = {key: value for key, value in os.environ.items() if key in _HOST_ENV}
    env.update(PATH=os.defpath, MATLAB_PREFDIR=str(folder / 'preferences'),
               CAIRN_MATLAB_GRAPH_DRIVER=request['driver'], CAIRN_MATLAB_GRAPH_REQUEST=str(request_path),
               CAIRN_MATLAB_GRAPH_REPORT=str(report_path))
    (folder / 'preferences').mkdir()
    try:
        completed = subprocess.run([runtime['launcher'], '-sd', str(folder), '-batch', _START],
                                   cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    except OSError as error:
        raise ValueError('MATLAB could not start') from error
    if completed.returncode:
        raise ValueError('MATLAB could not complete the verified request')
    return _read(_plain_file(folder, report_path.name), _REPORT_LIMIT)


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
    if (select._verify_revision(root, 'HEAD', local=True) != request['commit']
            or identity(root, config=config) != runtime):
        raise ValueError('MATLAB acquisition or runtime changed during execution')
    for name in sorted(verified):
        _committed_file(root, tracked, name)
    failed = any(not result['passed']
                 for file in evidence['files'].values() for result in file['outcomes'].values())
    return int(failed), evidence


def fold(root, paths, status, raw, *, config, **options):
    """Return the per-file rows of a verified MATLAB report: one case's pass is one test's pass."""
    rows = {}
    for path, file in raw['files'].items():
        outcomes = {name: 'passed' if outcome['passed'] else 'failed'
                    for name, outcome in file['outcomes'].items()}
        row = classify_file(file['collected'], outcomes)
        row['seconds'] = sum(outcome['duration'] for outcome in file['outcomes'].values())
        rows[path] = row
    return rows, ''


def collect(release, candidate, raw, paths, *, config):
    """Return the release acquisition's exact case ids (``graph_release.collect_native``)."""
    return release.collect_native(candidate, raw, set(paths), config=config)


def receipts(release, candidate, raw, paths, expected, origin, *, config):
    """Admit the release receipts of a MATLAB run (``graph_release.native_receipts``)."""
    return release.native_receipts(candidate, raw, set(paths), expected, origin, config=config)
