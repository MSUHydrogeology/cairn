# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Rust's native tests (``cargo test``) in the graph's committed checkout.

This is the Rust row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners
share; ``languages/launch.py`` holds the code every native runner shares. Cargo's own test harness is the driver, so
this module has no driver file. One cargo run covers every requested file, because cargo builds each crate once into
a shared target folder.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. The locked crates' build scripts run at
build time and the compiled test program runs unsandboxed, both with your rights; the ``Cargo.lock`` checksum, not a
refusal, constrains the crates. Cargo checks a crate's checksum when it unpacks the crate into the host folder
(``CAIRN_CARGO_HOME``), not when it builds from the unpacked files, so that folder is trusted as Julia's depot is.
Nothing is downloaded during a run: the crates are fetched once, by hand, into the host folder.

Promises:
- Find ``cargo`` and ``rustc`` from the host (``CAIRN_CARGO``, ``CAIRN_RUSTC``, else the environment record, else Homebrew's on the Mac), never from
  project settings, and give cargo only ``CARGO_HOME``, ``CARGO_NET_OFFLINE``, ``CARGO_TARGET_DIR`` and ``RUSTC``.
- Read no cargo configuration: refuse a ``.cargo`` folder from the checkout root down to the copy folder, a cargo
  configuration file in a folder above the checkout and one in the host folder.
- Check ``cargo metadata`` before building: the workspace is the copy folder, every package is a registry package whose
  checksum in ``Cargo.lock`` is its pin (and the two package sets are equal), no ``build``, ``[patch]``, ``[replace]``,
  path, git, build-script or procedural-macro target belongs to the copy itself, the requested file is the one test
  target's source, and no target says ``harness = false``.
- After the build, every source in the dependency-info files lies in the checkout or the host folder's crates.
- Give no pass unless the ``running N tests`` line, the ``test ... ok`` lines and the one final ``test result`` line
  agree with the ``--list`` plan and with each other; an ignored test is incomplete, a skip at its mark with the
  ``ignored, <reason>`` text as its reason; a run with no summary fails.
- Return evidence only for the requested files, cases and verified runtime, setup, manifest and lock.
"""

import hashlib
import os
from pathlib import Path
import re
import tomllib

from ...core import formats, process
from .. import interpreted
from .. import launch as shared

_BRIDGE_PATH = '_test_graph/languages/rust/runner.py'  # this file, below the tool folder
RUSTC = ('CAIRN_RUSTC', '/opt/homebrew/bin/rustc', ['-vV'])  # the compiler's host setting, default and probe
_FORBIDDEN = ('build.rs', '*/build.rs', 'rust-toolchain', '*/rust-toolchain', 'rust-toolchain.toml',
              '*/rust-toolchain.toml', '.cargo/*', '*/.cargo/*')
_REGISTRIES = ('registry+https://github.com/rust-lang/crates.io-index', 'sparse+https://index.crates.io/')
_HOME_FILES = ('config', 'config.toml')
_LIST_LINE = re.compile(r'(?P<name>.+): test\Z')
_COUNT_LINE = re.compile(r'(?P<tests>\d+) tests?, 0 benchmarks\Z')
_RUNNING_LINE = re.compile(r'running (?P<count>\d+) tests?\Z')
_CASE_LINE = re.compile(r'test (?P<name>.+) \.\.\. (?P<state>ok|FAILED|ignored)(?:, (?P<reason>.*))?\Z')
_RESULT_LINE = re.compile(r'test result: (?P<state>ok|FAILED)\. (?P<passed>\d+) passed; (?P<failed>\d+) failed; '
                          r'(?P<ignored>\d+) ignored; \d+ measured; \d+ filtered out; finished in (?P<seconds>[\d.]+)s\Z')
_OUTCOME = {'ok': 'passed', 'FAILED': 'failed', 'ignored': 'incomplete'}


def _facts(root, config, program):
    """Read the installed cargo and rustc, the manifest and lock and the host folder (the identity's fields)."""
    rustc = shared.toolchain(*RUSTC, root=root, project_root=config.get('environment_root', root),
                             recorded=('compilers', 'rustc'))
    home = _cargo_home(root)
    folder = shared.folder(config, 'rust')
    tracked = shared.head_tracked(root)
    _, manifest = shared.committed_file(root, tracked, shared.join(folder, 'Cargo.toml'))
    _, lock = shared.committed_file(root, tracked, shared.join(folder, 'Cargo.lock'))
    return {
        **interpreted.standard(program), 'rustc_path': rustc['path'], 'rustc_version': rustc['version'],
        'rustc_sha256': rustc['sha256'], 'rustc_version_sha256': rustc['version_sha256'], 'cargo_home': str(home),
        'manifest_sha256': hashlib.sha256(manifest).hexdigest(), 'lock_sha256': hashlib.sha256(lock).hexdigest(),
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
    """Return the ``[(case, outcome, reason)]`` rows of a ``cargo test`` run, or raise when the output is not trustworthy.

    ``reason`` is an ignored case's ``ignored, <reason>`` text, or None.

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
            reason = found['reason'] if found['state'] == 'ignored' else None
            rows.append((found['name'], _OUTCOME[found['state']], reason or None))
    result = results[0]
    kinds = [outcome for _, outcome, _ in rows]
    names = [name for name, _, _ in rows]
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


def _cargo(unit, arguments, folder, env):
    """Run cargo with its standard output sent to the report descriptor (the build messages stay on standard error)."""
    argv = ['/bin/sh', '-c', 'exec "$0" "$@" >&"$CAIRN_REPORT_FD"', unit.launch.runtime['path'], *arguments]
    code, output, report = interpreted.run_unit(ROW, unit, argv, env, report=True, check=False, cwd=folder)
    return code, output.decode('utf-8', 'replace'), report.decode('utf-8', 'replace')


def _fail(message, output):
    tail = output.strip()[-400:]
    return ValueError(message + (f': {tail}' if tail else ''))


def _plan(root, config, tracked, runtime, paths):
    """Refuse a cargo configuration and a manifest that may not run; return the manifest and lock to verify."""
    folder = shared.folder(config, 'rust')
    refuse_cargo_config(root, folder)
    names = (shared.join(folder, 'Cargo.toml'), shared.join(folder, 'Cargo.lock'))
    for name in names:
        shared.committed_file(root, tracked, name)
    check_manifest(_toml(root, tracked, names[0]))
    return names, ()


def _toml(root, tracked, name):
    try:
        return tomllib.loads(shared.committed_file(root, tracked, name)[1].decode('utf-8'))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError('Cargo.toml or Cargo.lock is not valid TOML') from error


def _execute(unit):
    """Run cargo for each file (metadata, then a list, then a run) and return the report dictionary."""
    launch, runtime = unit.launch, unit.launch.runtime
    root, folder = launch.root, shared.folder(launch.config, 'rust')
    lock = _toml(root, launch.tracked, shared.join(folder, 'Cargo.lock'))
    report = {'commit': launch.commit, 'runtime': {'path': runtime['path'], 'version': runtime['version']},
              'files': {}, 'rows': [], 'skips': [], 'error': None}
    work = root.joinpath(*([folder] if folder else []))
    target = unit.folder / 'target'
    env = interpreted.scratch_env(unit, {
        'CARGO_HOME': runtime['cargo_home'], 'CARGO_NET_OFFLINE': 'true', 'CARGO_TARGET_DIR': str(target),
        'RUSTC': runtime['rustc_path']})
    flags = ['--manifest-path', str(work / 'Cargo.toml'), '--offline', '--locked']
    code, output, text = _cargo(unit, ['metadata', '--format-version', '1', *flags], work, env)
    if code:
        raise _fail('cargo metadata failed', output)
    metadata = formats.load_json(text.encode('utf-8'), process.REPORT_LIMIT)
    for name, path in unit.files:
        test = check_metadata(metadata, lock, root, folder, runtime['cargo_home'], path)
        code, output, text = _cargo(unit, ['test', *flags, '--test', test, '--', '--list'], work, env)
        if code:
            raise _fail('cargo could not build or list the tests', output)
        planned = parse_list(text)
        code, output, text = _cargo(unit, ['test', *flags, '--test', test, '--', '--test-threads=1'], work, env)
        try:
            rows, seconds = parse_run(text, planned, code)
        except ValueError as error:
            raise _fail(str(error), output) from error
        report['files'][name] = {'origin': str(path), 'planned': planned}
        report['rows'] += [{'file': name, 'case': case, 'outcome': outcome, 'seconds': seconds / len(rows)}
                           for case, outcome, _ in rows]
        report['skips'] += [{'file': name, 'case': case, 'kind': 'skipped', 'reason': shared.plain_reason(reason),
                             'where': 'mark'}
                            for case, outcome, reason in rows if outcome == 'incomplete']  # ``#[ignore]`` marks a case
    check_sources(dependency_sources(target, work), root, runtime['cargo_home'], target)
    return report


ROW = interpreted.Row(
    'rust', 'cargo', 'CAIRN_CARGO', '/opt/homebrew/bin/cargo', ['-vV'], _BRIDGE_PATH, _BRIDGE_PATH,
    lambda runtime: {'path': runtime['path'], 'version': runtime['version']}, refused=_FORBIDDEN, one_child=True,
    recorded='cargo', section='compilers', identity_facts=_facts, plan=_plan, execute=_execute,
    shape=lambda raw, request: raw)

globals().update(interpreted.interface(ROW))
