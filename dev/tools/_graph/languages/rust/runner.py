# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Rust's native tests (``cargo test``) in the graph's committed checkout.

This is the Rust side of the interface ``core/runner.py`` describes; ``languages/native.py`` holds the launch code
every native runner shares. Cargo's own test harness is the driver, so this module has no driver file.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. The locked crates' build scripts run at
build time and the compiled test program runs unsandboxed, both with your rights; the ``Cargo.lock`` checksum, not a
refusal, constrains the crates. Cargo checks a crate's checksum when it unpacks the crate into the host folder
(``CAIRN_CARGO_HOME``), not when it builds from the unpacked files, so that folder is trusted as Julia's depot is.
Nothing is downloaded during a run: the crates are fetched once, by hand, into the host folder.

Promises:
- Find ``cargo`` and ``rustc`` from the host (``CAIRN_CARGO``, ``CAIRN_RUSTC``, else Homebrew's), never from project
  settings, and give cargo only ``CARGO_HOME``, ``CARGO_NET_OFFLINE``, ``CARGO_TARGET_DIR`` and ``RUSTC``.
- Read no cargo configuration: refuse a ``.cargo`` folder from the checkout root down to the copy folder, a cargo
  configuration file in a folder above the checkout and one in the host folder.
- Check ``cargo metadata`` before building: the workspace is the copy folder, every package is a registry package whose
  checksum in ``Cargo.lock`` is its pin (and the two package sets are equal), no ``build``, ``[patch]``, ``[replace]``,
  path, git, build-script or procedural-macro target belongs to the copy itself, the requested file is the one test
  target's source, and no target says ``harness = false``.
- After the build, every source in the dependency-info files lies in the checkout or the host folder's crates.
- Give no pass unless the ``running N tests`` line, the ``test ... ok`` lines and the one final ``test result`` line
  agree with the ``--list`` plan and with each other; an ignored test is incomplete; a run with no summary fails.
- Return evidence only for the requested files, cases and verified runtime, setup, manifest and lock.
"""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import tomllib

from .. import native as shared

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # cargo reports once, at the end of each file

_BRIDGE_PATH = '_graph/languages/rust/runner.py'  # this file, below the tool folder
_FORBIDDEN = ('build.rs', '*/build.rs', 'rust-toolchain', '*/rust-toolchain', 'rust-toolchain.toml',
              '*/rust-toolchain.toml', '.cargo/*', '*/.cargo/*')
_REGISTRIES = ('registry+https://github.com/rust-lang/crates.io-index', 'sparse+https://index.crates.io/')
_HOME_FILES = ('config', 'config.toml')
_LIST_LINE = re.compile(r'(?P<name>.+): test\Z')
_COUNT_LINE = re.compile(r'(?P<tests>\d+) tests?, 0 benchmarks\Z')
_RUNNING_LINE = re.compile(r'running (?P<count>\d+) tests?\Z')
_CASE_LINE = re.compile(r'test (?P<name>.+) \.\.\. (?P<state>ok|FAILED|ignored)(?:, .*)?\Z')
_RESULT_LINE = re.compile(r'test result: (?P<state>ok|FAILED)\. (?P<passed>\d+) passed; (?P<failed>\d+) failed; '
                          r'(?P<ignored>\d+) ignored; \d+ measured; \d+ filtered out; finished in (?P<seconds>[\d.]+)s\Z')
_OUTCOME = {'ok': 'passed', 'FAILED': 'failed', 'ignored': 'incomplete'}


def _folder(config):
    """The folder (posix, ``''`` for the root) that holds the plugin's setup file and the copy's ``Cargo.toml``."""
    parent = PurePosixPath(config['plugins']['rust']['setup']).parent
    return '' if str(parent) == '.' else parent.as_posix()


def _join(folder, name):
    return f'{folder}/{name}' if folder else name


def identity(root, *, config):
    """Read the installed cargo and rustc, the manifest and lock, the host folder and the bridge identity."""
    shared.refuse_host()
    root = Path(root).resolve()
    cargo = shared.toolchain('CAIRN_CARGO', '/opt/homebrew/bin/cargo', ['-vV'], root=root)
    rustc = shared.toolchain('CAIRN_RUSTC', '/opt/homebrew/bin/rustc', ['-vV'], root=root)
    home = _cargo_home(root)
    tracked = shared.select._list_revision(
        root, shared.select._verify_revision(root, 'HEAD', local=True), exact=True, local=True)
    folder = _folder(config)
    _, manifest = shared.committed_file(root, tracked, _join(folder, 'Cargo.toml'))
    _, lock = shared.committed_file(root, tracked, _join(folder, 'Cargo.lock'))
    return {
        'path': cargo['path'], 'version': cargo['version'], 'sha256': cargo['sha256'],
        'version_sha256': cargo['version_sha256'], 'rustc_path': rustc['path'], 'rustc_version': rustc['version'],
        'rustc_sha256': rustc['sha256'], 'rustc_version_sha256': rustc['version_sha256'], 'cargo_home': str(home),
        'manifest_sha256': hashlib.sha256(manifest).hexdigest(), 'lock_sha256': hashlib.sha256(lock).hexdigest(),
        **shared.source_hashes(root, config, bridge=_BRIDGE_PATH, driver=_BRIDGE_PATH),  # cargo test is the driver
    }


def _cargo_home(root):
    """The host folder cargo reads its crates from; it may hold no cargo configuration (Cairn owns it)."""
    home = shared.host_folder('CAIRN_CARGO_HOME', root)
    for entry in os.listdir(home):
        if entry.casefold() in _HOME_FILES:
            raise ValueError(f'the cargo host folder holds {entry}, which would configure cargo')
    return home


def refuse_cargo_config(root, folder):
    """Refuse any cargo configuration the run would read: ask the disk, as cargo does.

    A ``.cargo`` entry from the checkout root down to the copy folder is refused (``Path.exists`` follows the disk's
    case rule, so ``.CARGO`` is caught); above the checkout, a ``config`` or ``config.toml`` inside a ``.cargo`` is.
    """
    root = Path(root).resolve()
    here = root.joinpath(*([folder] if folder else []))
    for path in (here, *here.parents):
        inside = path == root or path.is_relative_to(root)
        marker = path / '.cargo'
        if inside and marker.exists():
            raise ValueError(f'a .cargo folder at {marker} would configure cargo')
        if not inside and any((marker / name).exists() for name in _HOME_FILES):
            raise ValueError(f'a cargo configuration at {marker} would configure cargo')


def _walk(table, key):
    """Yield every value stored under ``key`` anywhere in a parsed manifest."""
    if isinstance(table, dict):
        for name, value in table.items():
            if name == key:
                yield value
            yield from _walk(value, key)
    elif isinstance(table, list):
        for item in table:
            yield from _walk(item, key)


def check_manifest(manifest):
    """Refuse what a copy's own ``Cargo.toml`` may not say: ``build``, ``[patch]``, ``[replace]``, ``harness = false``."""
    if 'patch' in manifest or 'replace' in manifest:
        raise ValueError('the Cargo manifest may not use [patch] or [replace]')
    if 'build' in manifest.get('package', {}):
        raise ValueError('the Cargo manifest may not name a build script')
    if any(value is False for value in _walk(manifest, 'harness')):
        raise ValueError('a Cargo target may not turn off the test harness (harness = false)')


def lock_entries(lock):
    """Return ``{(name, version): checksum or None}`` for the packages of a parsed ``Cargo.lock``."""
    entries = {}
    for entry in lock.get('package', []):
        if not isinstance(entry, dict) or not all(isinstance(entry.get(key), str) for key in ('name', 'version')):
            raise ValueError('Cargo.lock holds a malformed package')
        if entry.get('source') is None:
            continue  # the copy's own package has no source and no checksum
        if entry['source'] not in _REGISTRIES:
            raise ValueError(f"package {entry['name']} does not come from crates.io")
        entries[(entry['name'], entry['version'])] = entry.get('checksum')
    return entries


def check_metadata(metadata, lock, root, folder, home, requested):
    """Check ``cargo metadata`` against the lock and the request; return the name of the one test target.

    ``requested`` is the absolute path of the test file. Every registry package must have a checksum in the lock, the
    two package sets must be equal, and every registry manifest must lie in the host folder's unpacked crates.
    """
    own = Path(root).resolve().joinpath(*([folder] if folder else []))
    members = metadata.get('workspace_members')
    if Path(metadata.get('workspace_root', '')).resolve() != own or not isinstance(members, list) or len(members) != 1:
        raise ValueError('the Cargo workspace is not the copy folder alone')
    found, mine = [], None
    registry_src = (Path(home) / 'registry' / 'src').resolve()
    locked = lock_entries(lock)
    for package in metadata.get('packages', []):
        if package.get('id') in members:
            if package.get('source') is not None or Path(package['manifest_path']).resolve() != own / 'Cargo.toml':
                raise ValueError('the Cargo package is not the copy\'s own manifest')
            mine = package
            continue
        if package.get('source') not in _REGISTRIES:
            raise ValueError(f"package {package.get('name')} is a path, git or foreign dependency")
        key = (package['name'], package['version'])
        found.append((key[0], key[1], locked.get(key)))
        if not Path(package['manifest_path']).resolve().is_relative_to(registry_src):
            raise ValueError(f"package {package['name']} was unpacked outside the host folder")
    if mine is None:
        raise ValueError('cargo metadata does not describe the copy')
    shared.check_pins(found)
    if {(name, version) for name, version, _ in found} != set(locked):
        raise ValueError('the Cargo packages differ from Cargo.lock')
    if any(kind in ('custom-build', 'proc-macro') for target in mine['targets'] for kind in target['kind']):
        raise ValueError('the copy may not hold a build script or a procedural macro')
    names = [target['name'] for target in mine['targets']
             if 'test' in target['kind'] and Path(target['src_path']).resolve() == Path(requested).resolve()]
    if len(names) != 1:
        raise ValueError('the requested file is not the source of exactly one cargo test target')
    return names[0]


def parse_list(text):
    """Return the test names of ``cargo test -- --list``; the output holds only name lines and one count."""
    names, counted = [], None
    for line in text.splitlines():
        if not line:
            continue
        found = _COUNT_LINE.fullmatch(line)
        if found and counted is None:
            counted = int(found['tests'])
        elif _LIST_LINE.fullmatch(line) and counted is None:
            names.append(_LIST_LINE.fullmatch(line)['name'])
        else:
            raise ValueError('cargo listed something other than tests')
    if counted != len(names) or not names:
        raise ValueError('the cargo test list and its count disagree')
    return names


def parse_run(text, planned, code):
    """Return the ``[(case, outcome)]`` rows of a ``cargo test`` run, or raise when the output is not trustworthy.

    The ``running N tests`` line, the case lines before the first ``failures:`` or result line, the one final
    ``test result`` line, the plan and the exit code must all agree. A test's own output cannot add a pass: a repeated
    or foreign case, a second result line or a count that disagrees is refused.
    """
    lines = text.split('\n')
    running = [(index, _RUNNING_LINE.fullmatch(line)) for index, line in enumerate(lines)
               if _RUNNING_LINE.fullmatch(line)]
    results = [_RESULT_LINE.fullmatch(line) for line in lines if _RESULT_LINE.fullmatch(line)]
    last = [line for line in lines if line.strip()][-1:]
    if len(running) != 1 or len(results) != 1 or last != [results[0].string]:
        raise ValueError('the cargo test output has no single running line and final result line')
    count, rows = int(running[0][1]['count']), []
    for line in lines[running[0][0] + 1:]:
        if line == 'failures:' or _RESULT_LINE.fullmatch(line):
            break
        found = _CASE_LINE.fullmatch(line)
        if found:
            rows.append((found['name'], _OUTCOME[found['state']]))
    result = results[0]
    kinds = [outcome for _, outcome in rows]
    names = [name for name, _ in rows]
    if (len(rows) != count or len(set(names)) != len(names) or sorted(names) != sorted(planned)
            or (kinds.count('passed'), kinds.count('failed'), kinds.count('incomplete'))
            != (int(result['passed']), int(result['failed']), int(result['ignored']))
            or (result['state'] == 'ok') != (kinds.count('failed') == 0) or bool(code) == (result['state'] == 'ok')):
        raise ValueError('the cargo test output does not agree with its plan')
    return rows, float(result['seconds'])


def dependency_sources(target, folder):
    """Return every source file the dependency-info files under ``target`` name, as absolute paths.

    A dependency-info file ends with one empty rule per source (``path:``); a path is relative to ``folder``.
    """
    sources = []
    for info in sorted(Path(target).rglob('*.d')):
        for line in info.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.endswith(':') and not line.startswith((' ', '#')):
                sources.append(Path(os.path.normpath(Path(folder) / line[:-1].replace('\\ ', ' '))))
    return sources


def check_sources(sources, root, home, target):
    """Refuse a compiled source that is not in the checkout, the host folder's unpacked crates or this run's target.

    The target folder holds what the locked crates' build scripts generated (serde_core writes ``private.rs`` there).
    """
    allowed = ((Path(home) / 'registry' / 'src').resolve(), Path(target).resolve())
    for source in sources:
        resolved = source.resolve()
        if resolved.is_relative_to(allowed[0]) or resolved.is_relative_to(allowed[1]):
            continue
        shared.check_origins(root, [(str(resolved), str(resolved))])


def _cargo(runtime, arguments, folder, env, seconds=3600):
    """Run cargo with its standard output sent to the report descriptor (the build messages stay on standard error)."""
    argv = ['/bin/sh', '-c', 'exec "$0" "$@" >&"$CAIRN_REPORT_FD"', runtime['path'], *arguments]
    code, output, report = shared.run_child(argv, env, folder, {'seconds': seconds, 'output': 16 << 20}, report=True)
    return code, output.decode('utf-8', 'replace'), report.decode('utf-8', 'replace')


def _fail(message, output):
    tail = output.strip()[-400:]
    return ValueError(message + (f': {tail}' if tail else ''))


def run(root, paths, *, config, collect_only=False, **options):
    """Execute exact tracked Rust test files; return ``(status, verified evidence)``.

    The status is 1 when any case failed and 0 otherwise. Release collection is refused.
    """
    if collect_only:
        shared.refuse_collect()
    shared.refuse_host()
    root = Path(root).resolve()
    paths = tuple(paths)
    runtime = identity(root, config=config)
    shared.check_scope(paths, config, 'rust')
    commit, tracked, driver_path, setup_path, setup_bytes, verified = shared.acquisition(
        root, config, 'rust', runtime, bridge=_BRIDGE_PATH, driver=_BRIDGE_PATH)
    shared.refuse_files(tracked, _FORBIDDEN)
    folder = _folder(config)
    refuse_cargo_config(root, folder)
    manifest_name, lock_name = _join(folder, 'Cargo.toml'), _join(folder, 'Cargo.lock')
    _, manifest_bytes = shared.committed_file(root, tracked, manifest_name)
    _, lock_bytes = shared.committed_file(root, tracked, lock_name)
    verified.update((manifest_name, lock_name))
    try:
        manifest, lock = tomllib.loads(manifest_bytes.decode('utf-8')), tomllib.loads(lock_bytes.decode('utf-8'))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError('Cargo.toml or Cargo.lock is not valid TOML') from error
    check_manifest(manifest)
    files = []
    for name in paths:
        path, _ = shared.committed_file(root, tracked, name)
        files.append((name, path))
        verified.add(name)
    request = {'commit': commit, 'collect_only': False, 'root': str(root),
               'files': [{'path': name, 'absolute': str(path)} for name, path in files]}
    bound = {'driver': {'path': shared.tool_file(config, _BRIDGE_PATH), 'sha256': runtime['driver_sha256']},
             'setup': {'path': config['plugins']['rust']['setup'], 'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    report = {'commit': commit, 'runtime': {'path': runtime['path'], 'version': runtime['version']},
              'files': {}, 'rows': [], 'error': None}
    work = root.joinpath(*([folder] if folder else []))
    with tempfile.TemporaryDirectory(prefix='cairn-rust-') as scratch:
        target = Path(scratch).resolve() / 'target'
        env = shared.child_env({
            'TMPDIR': str(scratch), 'CARGO_HOME': runtime['cargo_home'], 'CARGO_NET_OFFLINE': 'true',
            'CARGO_TARGET_DIR': str(target), 'RUSTC': runtime['rustc_path']})
        manifest_path = str(work / 'Cargo.toml')
        flags = ['--manifest-path', manifest_path, '--offline', '--locked']
        code, output, text = _cargo(runtime, ['metadata', '--format-version', '1', *flags], work, env)
        if code:
            raise _fail('cargo metadata failed', output)
        metadata = shared.load_json(text.encode('utf-8'))
        for name, path in files:
            test = check_metadata(metadata, lock, root, folder, runtime['cargo_home'], path)
            code, output, text = _cargo(runtime, ['test', *flags, '--test', test, '--', '--list'], work, env)
            if code:
                raise _fail('cargo could not build or list the tests', output)
            planned = parse_list(text)
            code, output, text = _cargo(runtime, ['test', *flags, '--test', test, '--', '--test-threads=1'], work, env)
            try:
                rows, seconds = parse_run(text, planned, code)
            except ValueError as error:
                raise _fail(str(error), output) from error
            report['files'][name] = {'origin': str(path), 'planned': planned}
            report['rows'] += [{'file': name, 'case': case, 'outcome': outcome, 'seconds': seconds / len(rows)}
                               for case, outcome in rows]
        check_sources(dependency_sources(target, work), root, runtime['cargo_home'], target)
    evidence = shared.validate_report(report, request, {'path': runtime['path'], 'version': runtime['version']},
                                      bound, runtime, backend='rust')
    shared.check_after(root, commit, tracked, verified, lambda: identity(root, config=config), runtime)
    return shared.failed(evidence), evidence


def fold(root, paths, status, raw, *, config, **options):
    """Return the per-file rows of a verified report: one case's pass is one test's pass."""
    return shared.fold(raw)


def collect(release, candidate, raw, paths, *, config):
    """Refuse: release collection is MATLAB-only."""
    shared.refuse_collect()


def receipts(release, candidate, raw, paths, expected, origin, *, config):
    """Refuse: release collection is MATLAB-only."""
    shared.refuse_collect()
