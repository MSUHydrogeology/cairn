# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The one table of the interpreted languages: JavaScript, Julia, R, Rust, MATLAB and Python.

``languages/<name>/runner.py`` for each is a ``Row`` (the tool's environment name, default, probe and version rule,
the fixed driver, the files it refuses, its limits and the few hooks only that language needs) bound to ``interface``
here; ``languages/launch.py`` holds the launch code every native runner shares, and ``build.py`` does the same for the
compiled four. This module adds what the five share: the identity (the program, the row's facts and the source
hashes), one child per test file (or one child for all files where start-up is costly), the report check, per-file
progress and parallel files.

Like pytest and MATLAB, a runner built here runs the branch's tracked code with your rights. The child's limits
(Node's ``--permission`` flags, Julia's depot and load path, R's ``--vanilla``, cargo's offline settings) are the rows'
own and stop honest mistakes; they do not hold against malicious code.

Python is a row too, with the one difference that is technical: pytest is a single process whose plug-in selects the
tests (``-m``, keyword, deselect, ``--lf``, the shuffle seed, xdist's distribution) and writes pytest's own results, so
it has no fixed driver, no setup file, no per-file child and no request-bound report. It accepts a project Python
setting. MATLAB uses a host launcher and can pass a project Python to its tests. Python's row
(``driver`` and ``expected`` are None) gets the shared launch: the identity (this file's hash included), the host
refusal, the committed acquisition and test files (a graph run needs them committed, like every
language), and the commit, runtime and input checks after the run. Its own ``execute(unit)`` starts pytest; its
plug-in, results checks, progress, ``-n`` and the release launch stay in ``python/``.

Rust and MATLAB keep an ``execute`` for what only they do (Rust's three cargo commands and their parsers; MATLAB's
request file, start-up script and preferences folder), and start their children through ``scratch_env`` and ``run_unit``
here, as the other rows do through ``_child``.

Promises:
- Bind host programs (``launch.toolchain``) or the selected project Python, the row's facts and this file into the
  evidence identity.
- Run a row's ``verify(root, paths)`` after the commit and forbidden-file checks and before any child starts; a
  ``ValueError`` from it ends the run with no child started.
- Start every child through ``run_unit`` with the row's limits and the unit's stop check; ``scratch_env`` gives the
  scratch-folder environment. Give every child the environment its row builds from ``process.child_env`` and the row's
  argument list.
- Parse every report with the strict ``launch.parse_lines``; a row's ``filter`` takes lines out before the parse and
  hands them to its ``after`` check, so no language's report may carry a line nobody checks.
- Save nothing for a file until that file's own report, ``after`` check and the commit, runtime and input checks
  have passed; each child has a scratch folder of its own.
- For a row with an observation stamp, check its installed inputs before and after execution and carry the same
  per-file observation through both the verified report and live progress.
- Report per-file progress only when the core passed the approved runtime and the runtime measured equals it.
- Classify native cases the same way in per-file progress and the final report, and save the same skips from both.
"""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
import hashlib
import importlib
import json
import os
from pathlib import Path
import tempfile
import threading

from ..core import formats, paths as test_graph_paths, process
from . import launch as shared

INTERPRETED_PATH = '_test_graph/languages/interpreted.py'  # this file, below the tool folder
NAMES = ('javascript', 'julia', 'r', 'rust', 'matlab', 'python')
_LIMITS = {'seconds': 3600, 'output': 16 << 20}


def standard(program):
    """Return the identity fields most rows bind: the program's path, version and hashes."""
    return {key: program[key] for key in ('path', 'version', 'sha256', 'version_sha256')}


def _facts(root, config, program):
    return standard(program)


def _keep(raw):
    return raw, None


@dataclass(frozen=True)
class Row:
    """One language: where its program comes from, its fixed driver, what it refuses and the hooks it needs.

    The hooks are called in this order, each at the point shown: ``precheck(root)`` before anything is measured;
    ``identity_facts(root, config, program)`` (the identity fields; ``standard(program)`` by default);
    ``verify(root, paths)`` (raises ``ValueError`` to refuse the run, before any child starts);
    ``plan(root, config, tracked, runtime, paths)`` giving ``(names to verify, extra request lines)``;
    ``child(runtime, folder, root, config, driver)`` giving ``(argv, env)``; ``filter(raw)`` giving
    ``(lines, removed)`` before the strict parse; ``after(root, config, tracked, runtime, removed)``; and, for the kept
    differences, ``execute(unit)`` (runs the unit and returns the raw report; with no ``expected`` it returns the row's
    own result, which ``run`` returns) and ``shape(raw, request)`` (turns it into the report dictionary).

    When ``observation_stamp(runtime)`` is supplied, it measures the installed inputs without loading project code.
    ``after`` must return the digest of the inputs the child reported for that unit.
    """

    plugin: str
    label: str  # the program's name in a message
    env: str  # the host setting that names the program
    default: object  # a path, or a function that returns one or None
    probe: object  # the version arguments (None: the row reads the version itself)
    bridge: str  # the runner module, below the tool folder
    driver: str  # the fixed report writer, below the tool folder (the bridge itself for Rust)
    expected: object  # runtime -> the runtime pair the report must name
    refused: tuple = ()  # tracked files that would change what the run loads
    limits: dict = field(default_factory=lambda: dict(_LIMITS))
    version: object = None  # a compiled pattern the program's version text must match
    needs: str = ''  # the refusal for a version outside the rule
    plain: bool = False  # refuse a program reached through a link
    check: object = None  # may refuse the program path further
    recorded: str = ''  # the local environment entry to try when the host variable is unset
    section: str = 'interpreters'  # the environment section that holds ``recorded``
    refusals: dict = field(default_factory=dict)  # the driver's refusal codes and their messages
    one_child: bool = False  # one child for every file (start-up or builds are costly)
    precheck: object = None
    identity_facts: object = _facts
    verify: object = None
    plan: object = None
    child: object = None
    filter: object = _keep
    after: object = None
    observation_stamp: object = None
    execute: object = None
    shape: object = None


@dataclass
class Unit:
    """One child's work: its files, its scratch folder, the extra request lines and the stop check."""

    launch: object
    files: list
    folder: Path
    extra: tuple
    watch: object
    options: dict = field(default_factory=dict)  # what the caller of ``run`` passed beyond the shared arguments


def identity(row, root, *, config):
    """Measure the evidence identity of an interpreted row.

    Promises:
    - Bind the row's facts and tool source hashes.
    - For a row with a recorded program, honor the invocation setting first and consult the caller's
      record before the Mac-only default.
    """
    root = Path(root).resolve()
    if row.env is None:
        facts = project_facts(selected_python(config, root)) if row.plugin == 'python' else {}
    else:
        caller = config.get('environment_root', root)
        entry = (row.section, row.recorded) if row.recorded else None
        from_record = bool(entry and not os.environ.get(row.env)
                           and shared.recorded_program(caller, *entry, row.env))
        try:
            program = shared.toolchain(row.env, row.default, row.probe, root=root, plain=row.plain, check=row.check,
                                       project_root=caller, recorded=entry)
        except ValueError as error:
            if not from_record:
                raise
            raise ValueError(f'the recorded {row.section}.{row.recorded} must name the installed launcher '
                             f'by its real path. {error}') from error
        if row.version is not None and not row.version.fullmatch(program['version']):
            raise ValueError(row.needs)
        facts = row.identity_facts(root, config, program)
    files = {'bridge': row.bridge, **({} if row.driver is None else {'driver': row.driver})}
    return {**facts, **shared.source_hashes(root, config, interpreted=INTERPRETED_PATH, **files)}


def selected_python(config, root):
    """Return the Python the table's Python entry selects (see ``python_program``), or None.

    Promises:
    - Read ``python_interpreter`` from the Python entry of ``config['plugins']``, with the caller's environment root.
    """
    entry = config.get('plugins', {}).get('python', {})
    return python_program({**entry, 'environment_root': config.get('environment_root')}, root)


def python_program(config, root, key='python_interpreter'):
    """Return a selected Python's launch path and checkout-stable binding, or None.

    Promises:
    - Read the named configuration key and return None when it is absent.
    - Preserve the executable spelling needed by virtual environments, and bind its bytes and venv settings.
    - Confirm tracked programs against the commit without executing them or consulting the tools binding.
    - Resolve host-record choices from the caller during an ordinary private acquisition.
    """
    value = config.get(key)
    if value is None:
        return None
    path, tracked = shared.project_program(value, 'CAIRN_PYTHON', None, root=root, section='interpreters',
                                           name='python', preserve_argv=True,
                                           environment_root=config.get('environment_root'))
    target = path.resolve(strict=True)
    if tracked and target != path:
        raise ValueError('the tracked Python executable changed while binding')
    sha = process.file_sha256(target)
    folder = path.parent.resolve()
    layout = []
    for directory in (folder, folder.parent):
        try:
            data = test_graph_paths.file_service().read_regular_bytes(directory / 'pyvenv.cfg', 64 * 1024, root=directory)
        except FileNotFoundError:
            data = b''
        layout.append(hashlib.sha256(data).hexdigest())
    if path.resolve(strict=True) != target:
        raise ValueError('project Python changed while binding')
    binding = hashlib.sha256(json.dumps([tracked or str(path), tracked or str(target), sha, layout]).encode()).hexdigest()
    return {'path': path, 'target': target, 'tracked': tracked, 'binding': binding}


def project_facts(project):
    """Return the selected Python's identity fields.

    Promises:
    - Bind the interpreter and list its tracked executable, when present, for acquisition checks.
    - Return no fields when no project Python was selected.
    """
    if project is None:
        return {}
    facts = {'project_python': project['binding']}
    if project['tracked']:
        facts['project_inputs'] = [project['tracked']]
    return facts


def _report(row, raw, request):
    """Return ``(report dictionary, lines the filter removed)`` for a child's raw report."""
    if row.shape is not None:
        return row.shape(raw, request), None
    lines, removed = row.filter(raw)
    return shared.parse_lines(lines), removed


def validate_report(row, raw, request, bound, runtime):
    """Return normalized evidence only when the raw report matches the bound request (the checks of ``launch``)."""
    report, _ = _report(row, raw, request)
    return shared.validate_report(report, request, row.expected(runtime), bound, runtime, backend=row.plugin,
                                  refusals=row.refusals)


def scratch_env(unit, extra):
    """Return a child's environment: kept host variables, ``TMPDIR`` as the scratch folder, ``extra``.

    Promises:
    - Return ``process.child_env`` of ``TMPDIR`` (the unit's scratch folder) and ``extra``, with the project's declared settings;
      a name in ``extra`` wins.
    """
    config = unit.launch.config
    return process.child_env({'TMPDIR': str(unit.folder), **extra}, root=config.get('environment_root', unit.launch.root),
                             drop=config.get('release_env_drop', ()))


def run_unit(row, unit, argv, env, *, report=False, check=True, cwd=None, stdin=b''):
    """Run one bounded child for ``unit`` and return ``(exit code, output bytes, report bytes)``.

    ``cwd`` is the unit's scratch folder unless given. With ``report`` the child gets the report descriptor.

    Promises:
    - Start one ``process.run_child`` with the row's limits and the unit's stop check, and return what it returns.
    - With ``check`` (the default), raise ``ValueError`` naming the row and the output's first 400 bytes when the child
      exits non-zero or, with ``report``, writes no report; with ``check`` false the caller judges the exit code.
    """
    code, output, found = process.run_child(argv, env, cwd or unit.folder, row.limits, stdin=stdin, report=report,
                                           watch=unit.watch)
    if check and (code or (report and not found)):
        tail = output[:400].decode('utf-8', 'replace').strip()
        raise ValueError(f'{row.label} could not complete the verified request' + (f': {tail}' if tail else ''))
    return code, output, found


def _child(row, unit):
    launch = unit.launch
    driver = str(launch.driver_path)
    argv, env = row.child(launch.runtime, unit.folder, launch.root, launch.config, driver)
    lines = shared.request_lines(launch.commit, launch.root, driver, launch.setup_path, unit.files, extra=unit.extra)
    return run_unit(row, unit, argv, env, report=True, stdin=lines)[2]


def _one(row, launch, files, extra, stop, options=None, *, stamp=None):
    """Run one unit and return its verified evidence; nothing of it counts before every check has passed.

    A row with no ``expected`` (pytest) selects and reports for itself: its ``execute(unit)`` result is returned as it
    is, after the commit, runtime and input checks.
    """

    def watch():
        if stop.is_set():
            raise ValueError('the run stopped')

    with tempfile.TemporaryDirectory(prefix=f'cairn-{row.plugin}-') as scratch:
        unit = Unit(launch, files, Path(scratch).resolve(), extra, watch, options or {})
        raw = row.execute(unit) if row.execute is not None else _child(row, unit)
        if row.expected is None:
            shared.check_after(launch.root, launch.commit, launch.tracked, launch.verified, launch.measure,
                               launch.runtime)
            return raw
        request = launch.request(files)
        report, removed = _report(row, raw, request)
        evidence = shared.validate_report(report, request, row.expected(launch.runtime), launch.bound, launch.runtime,
                                          backend=row.plugin, refusals=row.refusals)
        if row.after is not None:
            observed = row.after(launch.root, launch.config, launch.tracked, launch.runtime, removed)
            if row.observation_stamp is not None:
                if row.observation_stamp(launch.runtime) != stamp:
                    raise ValueError('the installed inputs changed during execution')
                for file in evidence['files'].values():
                    file['observation'] = f'v1:{stamp}:{observed}'
        shared.check_after(launch.root, launch.commit, launch.tracked, launch.verified, launch.measure,
                           launch.runtime)
    return evidence


def _note(folder, evidence):
    """Append one progress line per verified file (the form ``core/formats.py`` reads), with its skipped cases."""
    with open(folder / formats.PROGRESS_NAME, 'ab') as handle:
        for path, file in evidence['files'].items():
            outcomes = shared.case_outcomes(file['outcomes'])
            seconds = {case: result['duration'] for case, result in file['outcomes'].items()}
            line = {'kind': 'file', 'path': path, 'errors': False, 'collected': file['collected'],
                    'outcomes': outcomes, 'seconds': seconds}
            if 'observation' in file:
                line['observation'] = file['observation']
            skips = shared.skip_details(path, file)
            if skips:
                line['skips'] = skips
            handle.write(json.dumps(line).encode('utf-8') + b'\n')


def progress_check(line, result, evidence, workers):
    """Return a finished file's ``result`` with the skips its progress line saved (``launch.with_skips``).

    Promises:
    - Add the line's skips only when they describe every skipped case of the line's file; never refuse the result.
    """
    skips = line.get('skips', {})
    return shared.with_skips(line['path'], result, skips if isinstance(skips, dict) else {})


def run(row, root, paths, *, config, workers=None, progress=None, approved=None, **options):
    """Run the exact tracked test files requested for one runner row.

    Promises:
    - Check the launch and the row's file requirements before starting its tests.
    - Run a row with no expected-case function once, forwarding workers, progress
      and runner options. Return the row's own report after checking its inputs again.
    - For other rows, return status and verified evidence. Start one child per
      file, or one for all files when requested by the row, within the worker limit.
      Pass runner options to each execution unit.
    - For rows that report verified progress per file, refuse an unapproved
      runtime binding and call progress only after that file's evidence passes verification.
    """
    launch = shared.begin(row.plugin, root, paths, config, lambda path, *, config: identity(row, path, config=config),
                          bridge=row.bridge, driver=row.driver, precheck=row.precheck)
    shared.refuse_files(launch.tracked, row.refused)
    if row.verify is not None:
        row.verify(launch.root, launch.paths)
    names, extra = row.plan(launch.root, config, launch.tracked, launch.runtime, launch.paths) if row.plan else ((), ())
    launch.verified.update(names)
    files = launch.files()
    if row.expected is None:  # the row's tool selects and reports for itself: one unit, the row's own result
        return _one(row, launch, files, extra, threading.Event(), {**options, 'workers': workers, 'progress': progress})
    stamp = row.observation_stamp(launch.runtime) if row.observation_stamp is not None else None
    live = None
    if progress is not None and not row.one_child:
        from ..core.environment import core_binding  # noqa: PLC0415 (the core imports the runners lazily)
        if approved is None or core_binding(launch.runtime) != approved:
            raise ValueError('the runner runtime did not match the approved launch environment')
        live = tempfile.TemporaryDirectory(prefix=f'cairn-{row.plugin}-progress-')
        folder = Path(live.name).resolve()
        (folder / formats.PROGRESS_NAME).write_bytes(json.dumps({'kind': 'header'}).encode('utf-8') + b'\n')
    units = [files] if row.one_child else [[file] for file in files]
    stop, results = threading.Event(), {}
    try:
        if workers is None or workers < 2 or len(units) < 2 or row.one_child:
            for unit in units:
                evidence = _one(row, launch, unit, extra, stop, options, stamp=stamp)
                results.update(evidence['files'])
                if live is not None:
                    _note(folder, evidence)
                    progress(folder)
        else:
            with ThreadPoolExecutor(max_workers=min(workers, len(units))) as pool:
                pending = {pool.submit(_one, row, launch, unit, extra, stop, options, stamp=stamp) for unit in units}
                try:
                    while pending:
                        done, pending = wait(pending, return_when=FIRST_COMPLETED)
                        for future in done:
                            evidence = future.result()
                            results.update(evidence['files'])
                            if live is not None:
                                _note(folder, evidence)
                                progress(folder)
                except BaseException:
                    stop.set()
                    for future in pending:
                        future.cancel()
                    raise
            shared.check_after(launch.root, launch.commit, launch.tracked, launch.verified, launch.measure,
                               launch.runtime)
    finally:
        if live is not None:
            live.cleanup()
    return shared.failed({'files': results}), {**evidence, 'files': {name: results[name] for name in launch.paths}}


# ---------------------------------------------------------------------------
# The runner interface and the table
# ---------------------------------------------------------------------------


def interface(row):
    """Return the runner module's names for one row (``languages/__init__.py`` describes them).

    Promises:
    - Bind identity, launch and report validation to the supplied row.
    - Supply observation and progress interfaces when the row enables them.
    """

    def identity_of(root, *, config):
        return identity(row, root, config=config)

    def run_of(root, paths, *, config, **options):
        return run(row, root, paths, config=config, **options)

    def validate_of(raw, request, bound, runtime):
        return validate_report(row, raw, request, bound, runtime)

    names = {'validate_report': validate_of}
    if row.observation_stamp is not None:
        def observation_stamp_of(root, *, config):
            return row.observation_stamp(identity_of(root, config=config))

        names['observation_stamp'] = observation_stamp_of
    if not row.one_child:
        names.update(live_progress=True, progress_check=progress_check)
    return shared.interface(identity_of, run_of, **names)


def rows():
    """Return ``{plugin: Row}`` for the six rows (each runner module holds its own as ``ROW``)."""
    return {name: importlib.import_module(f'.{name}.runner', __package__).ROW for name in NAMES}
