# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The launch code every native test runner shares (``languages/<name>/runner.py`` keeps only its own differences).

A native runner resolves its program, checks the committed inputs, starts a fixed driver with one request
and reads one report. This module holds those language-neutral jobs once: the program lookup and its identity, host
package folders, package pins, forbidden files, the bounded child and its environment, the request and report forms,
the origin check, the refusals, and the fold of a verified report into the rows the core records.

The child report is lines of tab-separated text (``parse_lines``), because some languages ship no JSON reader:
``commit``, ``runtime`` (path, version), ``file`` (path, origin), ``plan`` (path, case), ``case`` (path, case,
outcome, seconds), ``skip`` (path, case, kind, reason, where), ``refuse`` (code) and a closing ``end``. A ``skip``
line names why an ``incomplete`` case did not finish: ``kind`` is ``skipped`` or ``xfailed`` (an expected failure),
``reason`` is the framework's text (``-`` when it gave none) and ``where`` is ``mark`` (a declaration skipped the case
before it ran), the source line of the skip call, or ``-``. A runner whose driver reports another form turns it into
the same report dictionary and calls ``validate_report``.

Like pytest and MATLAB, a plugin built on this module runs the branch's code with your rights.

Promises:
- ``project_program`` resolves project-selected programs and keeps tracked choices tied to the acquisition.
- ``toolchain`` accepts a selected host executable or finds one through host settings and defaults. It checks that the
  executable is outside the checkout and returns its path, version text and hashes.
- ``host_folder`` accepts only an absolute, existing folder outside the checkout with no path-list separator.
- ``check_pins`` refuses a package with no checksum and, when given an allowed set, any package outside it.
- ``read_locked`` and ``read_places`` read a copy's ``packages.csv`` (R's package list) and refuse a malformed one.
- ``run_child`` bounds time and merged output, stops descendants, and passes the caller's environment and input.
- ``validate_report`` returns evidence only for the requested files, the verified runtime and the requested origins;
  a planned case with no row, or a requested file with no result or an empty plan, counts as failed. A skip may
  describe only an ``incomplete`` case, once.
- ``fold`` saves every skipped case of a file with its kind, phase, reason and source (``with_skips``).
- ``begin`` refuses a file outside the plugin's scope (a row with no driver has only the batch
  bound), then binds the committed inputs; ``finish`` checks the report, then the commit, runtime and inputs again, and gives the status.
- ``interface`` builds the names ``languages/__init__.py`` describes for a runner from its ``identity`` and ``run``.
"""

from dataclasses import dataclass, field
import csv
import fnmatch
import hashlib
import io
import math
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path, PurePosixPath

from ..core import paths as test_graph_paths, process, store, trees

PROTOCOL = 1
INPUT_LIMIT = 2 * 1024 * 1024
FILE_LIMIT = 20_000
OUTCOMES = ('passed', 'failed', 'incomplete')
SKIP_KINDS = ('skipped', 'xfailed')
REASON_LIMIT = 4096  # the longest reason a saved skip keeps
LAUNCH_PATH = '_test_graph/languages/launch.py'  # this file, below the tool folder
PROCESS_PATH = '_test_graph/core/process.py'  # the bounded child it starts programs through
_NAME = re.compile(r'[A-Za-z0-9_+@.-]+')


def tool_file(config, name):
    """Promises:
    - Join the configured tool folder and ``name`` with a slash, omitting empty parts.
    """
    return '/'.join(part for part in (config['toolFolder'], name) if part)


def folder(config, plugin):
    """Promises:
    - Return the configured plugin setup file's parent as a POSIX path, or ``''`` for the project root.
    """
    parent = PurePosixPath(config['plugins'][plugin]['setup']).parent
    return '' if str(parent) == '.' else parent.as_posix()


def join(base, name):
    """Promises:
    - Return ``name`` unchanged for an empty base, otherwise append it to ``base`` with a slash.
    """
    return f'{base}/{name}' if base else name


# ---------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------


def plain_file(root, name):
    """Find a regular file through plain paths beneath a physical directory.

    Promises:
    - Return the path of a regular file named by a printable relative name, with
      no link on the way below ``root``.
    - Raise ``ValueError`` for a name with an empty, ``.`` or ``..`` part, a
      backslash or a colon, or for a file that is missing, linked or not regular.
    """
    if not isinstance(name, str) or not name.isprintable() or '\\' in name or ':' in name:
        raise ValueError('invalid native input path')
    parts = name.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise ValueError('invalid native input path')
    path = Path(root).joinpath(*parts)
    try:
        if (path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode)
                and not test_graph_paths.file_service().path_has_link(path, root=Path(root))):
            return path
    except (OSError, RuntimeError):      # RuntimeError: a file service refusal
        pass
    raise ValueError('native input is missing or is not a plain file')


def read(path, limit, follow_links=False):
    """Read bounded bytes from one regular file (the file service); a link is refused unless ``follow_links``.

    Promises:
    - Return at most ``limit`` bytes of one regular file; follow a link only with
      ``follow_links``.
    - Raise ``ValueError``, with no file content, for a file that is missing,
      linked, changed during the read or over the limit.
    """
    kernel = test_graph_paths.file_service()
    path = Path(path)
    try:
        return kernel.read_regular_bytes(path, limit, root=path.parent, follow_links=follow_links)
    except (OSError, kernel.FileError) as error:
        raise ValueError('native input or report is missing, linked, changed or over its limit') from error


def committed_file(root, tracked, name):
    """Return ``(path, bytes)`` of a tracked plain file whose bytes equal its blob in the acquisition commit.

    Promises:
    - Return the path and bytes of a tracked plain file whose bytes equal its blob
      in the acquisition commit.
    - Raise ``ValueError`` for a name that is not tracked or not a plain file, or
      whose bytes differ from the commit.
    """
    entry = tracked.get(name)
    if entry is None or entry[1] is not None:
        raise ValueError('native input is not a tracked plain file')
    path = plain_file(root, name)
    data = read(path, INPUT_LIMIT, follow_links=True)
    digest = trees.blob_digest(len(data))
    digest.update(data)
    if digest.hexdigest() != entry[0]:
        raise ValueError('native input differs from the acquisition commit')
    return path, data


def head_tracked(root):
    """Return the tracked files (``{name: (blob, link target)}``) of the checkout's ``HEAD`` commit.

    Promises:
    - List tracked entries from the verified HEAD revision through the Git reader.
    """
    commit = trees.verify_revision(root, 'HEAD')
    return trees.list_revision(root, commit)


def source_hashes(root, config, **files):
    """Return ``{name_sha256: digest}`` for this module and each named tool file (``bridge``, ``driver``).

    Promises:
    - Return the SHA-256 of this module and of each named tool file, read as plain
      files under ``root``, keyed ``<name>_sha256``.
    - Raise ``ValueError`` when a named file is missing, linked or over the input
      limit.
    """
    paths = {'launch': LAUNCH_PATH, 'process': PROCESS_PATH, **files}
    return {f'{key}_sha256': hashlib.sha256(read(plain_file(root, tool_file(config, name)), INPUT_LIMIT, follow_links=True)).hexdigest()
            for key, name in paths.items()}


# ---------------------------------------------------------------------------
# The host: programs, folders, environment
# ---------------------------------------------------------------------------


def same_folder(path, folder):
    """Return whether a resolved path is in a folder, including case aliases.

    Promises:
    - Compare each resolved ancestor with ``folder`` by filesystem identity.
    - Return false when no ancestor is the folder.
    """
    path, folder = Path(path).resolve(strict=True), Path(folder).resolve(strict=True)
    return any(os.path.samefile(part, folder) for part in (path, *path.parents))


def _named_in_folder(path, folder):
    """Check lexical ancestors as well as the resolved target."""
    return any(os.path.samefile(part, folder) for part in (path, *path.parents)) or same_folder(path, folder)


def recorded_program(caller, section, name, env_name):
    """Return a host program's recorded spelling.

    Promises:
    - Return the stored path unchanged, or None if the entry is absent or marked unused.
    - Refuse a stale entry and name the entry and its invocation override.
    """
    record = test_graph_paths.session_kernel().read_environment(Path(caller)).get(section, {}).get(name, {})
    if record.get('state') == 'stale':
        raise ValueError(f'the recorded {section}.{name} is stale. Refresh the entry or set {env_name}.')
    entry = record.get('value')
    return entry.get('path') if isinstance(entry, dict) else entry


def project_program(value, env_name, default, *, root, section='compilers', name=None, executable=True,
                    preserve_argv=False, environment_root=None):
    """Resolve a project program or its host fallback without running it.

    Promises:
    - Refuse network-share spellings before any filesystem access.
    - Bind checkout-relative files to their committed bytes.
    - For a bare name, prefer an invocation override to the caller's recorded choice and use the fixed absolute PATH
      when neither is configured. Refuse a stale recorded choice unless overridden.
    - Return the resolved path and a tracked name, or None for a host file.
    - With ``preserve_argv``, preserve the checked spelling of a host program's path.
    - Use ``environment_root`` for the caller's local record when supplied. Refuse absolute paths
      controlled by the caller's Git index or an enclosing worktree of the same repository,
      or inside a separate acquisition.
    """
    if value is not None and (not isinstance(value, str) or not value or not value.isprintable()):
        raise ValueError('program name must be printable text')
    if value is not None and len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
        raise ValueError('network-share program paths are not allowed')
    root = Path(root).resolve()
    if value is not None and not Path(value).is_absolute() and ('/' in value or '\\' in value):
        path, _ = committed_file(root, head_tracked(root), value)
        if executable and not os.access(path, os.X_OK):
            raise ValueError('project program is not executable')
        return path, value
    caller = root if environment_root is None else Path(environment_root).resolve()
    if value is not None and not Path(value).is_absolute():
        selected = os.environ.get(env_name) or recorded_program(caller, section, name or value, env_name)
        value = selected or shutil.which(
            value, path=os.pathsep.join(p for p in os.defpath.split(os.pathsep) if os.path.isabs(p)))
    if value is None:
        value = os.environ.get(env_name) or (default() if callable(default) else default)
    if not value or len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
        raise ValueError(f'{env_name} does not name an available local program')
    given = Path(value)
    if not given.is_absolute():
        raise ValueError(f'{env_name} must name an absolute program')
    path = given.resolve(strict=True)
    if caller != root and _named_in_folder(given, root):
        raise ValueError('an absolute program path may not lie inside the private checkout')
    if test_graph_paths.session_kernel().is_tracked_program(caller, given):
        raise ValueError('Git tracks the absolute program or its environment. Use a plain checkout-relative path '
                         'to a tracked executable or name an untracked installation.')
    if not path.is_file() or executable and not os.access(path, os.X_OK):
        raise ValueError('program is not an executable regular file' if executable else 'file is not regular')
    return (given if preserve_argv else path), None


def host_selection(env_name, default, *, recorded=None, caller=None, anywhere=False):
    """Return the program the host setting, the environment record or the Mac default names.

    Promises:
    - Prefer the named setting, then the caller's record entry ``recorded`` (a ``(section, name)`` pair), then
      ``default`` (a path or a function that returns one or None), used on the Mac only unless ``anywhere`` says
      the default is derived from another selected tool, not guessed.
    - Off the Mac, with neither setting nor record, raise ``ValueError`` naming the setting and the command that
      records the entry.
    """
    value = os.environ.get(env_name)
    if value:
        return value
    if recorded is not None and caller is not None:
        try:
            value = recorded_program(caller, *recorded, env_name)
        except RuntimeError:  # the session kernel cannot read a record here: treat it as none
            value = None
        if value:
            return value
    if anywhere or sys.platform == 'darwin':
        value = default() if callable(default) else default
        if value:
            return value
    how = f' or record it with: python dev/tools/session.py environment set {recorded[0]} {recorded[1]} \'{{"path": "<path>", "version": "<version>"}}\'' if recorded else ''
    raise ValueError(f'{env_name} is unset: name the installed program on the host{how}')


def toolchain(env_name, default, version_args, *, root, plain=False, check=None, selected=None, project_root=None,
              recorded=None, anywhere=False):
    """Return the identity of a selected or host-discovered executable.

    Promises:
    - Use ``selected`` first, including a project-selected host path, then the named environment variable, then
      the caller's record entry ``recorded`` (a ``(section, name)`` pair), then ``default`` (a path or a function
      that returns one or None) on the Mac only. Off the Mac a tool with no setting or record is refused with
      the setting and the command that records it.
    - Require an absolute, regular executable whose given and resolved paths are outside the checkout. Require a
      plain path when ``plain`` is set and apply ``check`` to the resolved path when supplied.
    - For a program already selected by ``project_program``, allow an untracked executable inside
      ``project_root`` when measuring that same checkout. Keep refusing paths inside a private acquisition.
    - Return the resolved path and byte hash. With ``version_args``, run one bounded probe and return its first line,
      trimmed output and a hash of the raw output.

    Returns
    -------
    dict
        ``path`` (the resolved program), ``sha256`` (its bytes), ``version`` (the first line of the output, or
        ``''``), ``output`` (all of it) and ``version_sha256``.
    """
    value = selected if selected is not None else host_selection(
        env_name, default, recorded=recorded, caller=Path(project_root or root).resolve(), anywhere=anywhere)
    given = Path(value)
    if not given.is_absolute():
        raise ValueError(f'{env_name} must name an absolute program')
    root = Path(root).resolve()
    try:
        path = given.resolve(strict=True)
        if _named_in_folder(given, root) and (
                selected is None or project_root is None or Path(project_root).resolve() != root
                or test_graph_paths.session_kernel().is_tracked_program(root, given)):
            raise ValueError(f'the program {env_name} names lies inside the checkout')
        if (plain and path != given) or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError(f'the program {env_name} names must be a plain executable file')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'the program {env_name} names is unavailable') from error
    if check is not None:
        check(path)
    identity = {'path': str(path), 'sha256': process.file_sha256(path), 'version': '', 'version_sha256': '', 'output': ''}
    if version_args:
        with tempfile.TemporaryDirectory(prefix='cairn-version-') as folder:
            code, output, _ = process.run_child([str(path), *version_args], process.child_env(), Path(folder),
                                        {'seconds': 30, 'output': 4096})
        text = output.decode('utf-8', 'replace').strip()
        if code or not text or not text.splitlines()[0].isprintable():
            raise ValueError(f'the program {env_name} names did not report its version')
        identity['version'] = text.splitlines()[0].strip()
        identity['output'] = text
        identity['version_sha256'] = hashlib.sha256(output).hexdigest()
    return identity


def host_folder(env_name, root, value=None):
    """Return an existing host-set package folder.

    Promises:
    - Read the folder from ``env_name``, or from ``value`` when the caller found it elsewhere (named as ``env_name``).
    - Refuse invalid folder spellings before inspecting the filesystem.
    - Return the resolved path of an existing folder outside the checkout.
    - Keep path-list separators out of the folder and checkout paths.
    """
    value = os.environ.get(env_name) if value is None else value
    if not value:
        raise ValueError(f'{env_name} is unset: name the host folder')
    reason = test_graph_paths.session_kernel().folder_refusal(value, Path(root))
    if reason is not None:
        raise ValueError(f'{env_name}: {reason}')
    folder = Path(value)
    try:
        resolved = folder.resolve(strict=True)
        if os.pathsep in str(resolved):
            raise ValueError(f'{env_name} resolves to a path with a path-list separator. Name another folder.')
        if not resolved.is_dir():
            raise ValueError(f'{env_name} must name an existing folder')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'{env_name} is unavailable') from error
    return resolved


def check_pins(found, allowed=None):
    """Check package pins from a language's lock file.

    Promises:
    - Return sorted ``(name, version, checksum)`` tuples.
    - Raise ``ValueError`` for a malformed entry, a missing checksum or a name outside a supplied ``allowed`` set.
    """
    pins = []
    for entry in found:
        if not (isinstance(entry, (tuple, list)) and len(entry) == 3
                and all(isinstance(part, str) and part for part in entry[:2])):
            raise ValueError('a package pin is malformed')
        name, version, checksum = entry
        if not isinstance(checksum, str) or not checksum:
            raise ValueError(f'package {name} has no checksum in the lock file')
        if allowed is not None and name not in allowed:
            raise ValueError(f'package {name} is not on the allowed list')
        pins.append((name, version, checksum))
    return sorted(pins)


_PLACES = ('library', 'host')  # where an R package may load from


def _rows(data):
    """Return the ``(name, version, sha256, place)`` rows of a ``packages.csv``.

    The header is ``package,version,sha256`` (every package in R's own library) or ``package,version,sha256,place``.
    """
    try:
        rows = list(csv.reader(io.StringIO(data.decode('utf-8'))))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError('packages.csv is not readable') from error
    plain, placed = ['package', 'version', 'sha256'], ['package', 'version', 'sha256', 'place']
    if not rows or rows[0] not in (plain, placed) or len(rows) < 2:
        raise ValueError('packages.csv must have the header package,version,sha256[,place] and at least one row')
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('packages.csv has a malformed row')
    found = [(*row[:3], row[3] if len(row) == 4 else 'library') for row in rows[1:]]
    if any(place not in _PLACES for *_, place in found):
        raise ValueError('packages.csv names a place other than library or host')
    return found


def read_locked(data):
    """Return the sorted ``(name, version, checksum)`` rows of a ``packages.csv``.

    Promises:
    - Refuse an unreadable file, a wrong header, a malformed row, a package with no checksum and a package listed twice.
    """
    pins = check_pins([row[:3] for row in _rows(data)])
    if len({name for name, _, _ in pins}) != len(pins):
        raise ValueError('packages.csv lists a package twice')
    return pins


def read_places(data):
    """Return ``{name: place}`` for a ``packages.csv``: ``library`` (R's own) or ``host`` (the host folder).

    Promises:
    - Return a place for every listed package, and refuse any file ``read_locked`` refuses or a place other than
      ``library`` or ``host``.
    """
    read_locked(data)
    return {name: place for name, _, _, place in _rows(data)}


def refuse_files(tracked, patterns):
    """Check for tracked files that change what a language loads.

    Promises:
    - Match tracked paths against the forbidden patterns without regard to case.
    - Raise ``ValueError`` naming the first matching path in sorted order.
    """
    folded = [pattern.casefold() for pattern in patterns]
    for name in sorted(tracked):
        if any(fnmatch.fnmatchcase(name.casefold(), pattern) for pattern in folded):
            raise ValueError(f'the tracked file {name} would change what the run loads')


# ---------------------------------------------------------------------------
# The request and the report
# ---------------------------------------------------------------------------


def _field(value):
    if not isinstance(value, str) or not value or not value.isprintable() or '\t' in value:
        raise ValueError('a native request or report field is not plain text')
    return value


def request_lines(commit, root, driver, setup, files, *, extra=()):
    """Promises:
    - Return UTF-8 bytes with tab-separated fields on each line. Write the protocol, commit, root, driver and
      setup, then any extra key-value pairs, then each requested file's relative and absolute paths in order.
    - Raise ``ValueError`` for empty or nonprintable fields.
    """
    lines = [('protocol', str(PROTOCOL)), ('commit', commit), ('root', str(root)), ('driver', str(driver)),
             ('setup', str(setup)), *extra, *(('file', path, str(absolute)) for path, absolute in files)]
    return ''.join('\t'.join(_field(part) for part in line) + '\n' for line in lines).encode('utf-8')


def parse_lines(text):
    """Read a child's line report.

    Promises:
    - Parse text or UTF-8 bytes into the dictionary ``validate_report`` takes. Keep plan, case and skip
      entries for that check.
    - Require a final ``end`` line with a newline. Raise ``ValueError`` for a truncated report, unknown or
      malformed lines, repeated commit, runtime, refusal or file declarations, or a plan before its file.
    """
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8')
        except UnicodeDecodeError as error:
            raise ValueError('invalid native report') from error
    if not text.endswith('\n'):
        raise ValueError('invalid native report')
    report = {'commit': None, 'runtime': None, 'files': {}, 'rows': [], 'skips': [], 'error': None, 'done': False}
    for line in text.split('\n')[:-1]:
        if report['done']:
            raise ValueError('invalid native report')
        kind, *fields = line.split('\t')
        shape = {'commit': 1, 'runtime': 2, 'file': 2, 'plan': 2, 'case': 4, 'skip': 5, 'refuse': 1, 'end': 0}.get(kind)
        if shape is None or len(fields) != shape or not all(
                field and field.isprintable() for field in fields) and kind != 'end':
            raise ValueError('invalid native report')
        if kind == 'commit' and report['commit'] is None:
            report['commit'] = fields[0]
        elif kind == 'runtime' and report['runtime'] is None:
            report['runtime'] = {'path': fields[0], 'version': fields[1]}
        elif kind == 'refuse' and report['error'] is None:
            report['error'] = fields[0]
        elif kind == 'file':
            if fields[0] in report['files']:
                raise ValueError('invalid native report')
            report['files'][fields[0]] = {'origin': fields[1], 'planned': []}
        elif kind == 'plan':
            entry = report['files'].get(fields[0])
            if entry is None:
                raise ValueError('invalid native report')
            entry['planned'].append(fields[1])
        elif kind == 'case':
            try:
                seconds = float(fields[3])
            except ValueError as error:
                raise ValueError('invalid native report') from error
            report['rows'].append({'file': fields[0], 'case': fields[1], 'outcome': fields[2], 'seconds': seconds})
        elif kind == 'skip':
            report['skips'].append(dict(zip(('file', 'case', 'kind', 'reason', 'where'), fields)))
        elif kind == 'end':
            report['done'] = True
        else:
            raise ValueError('invalid native report')
    if not report['done']:
        raise ValueError('invalid native report')
    del report['done']
    return report


def plain_reason(text):
    """Return a skip reason as one line of printable text for a ``skip`` row, or ``-`` when it is empty.

    Promises:
    - Replace each character that is not printable (a tab or line end included) with a space and collapse runs of
      spaces; return ``-`` for text that is not a string or is empty after that.
    """
    if not isinstance(text, str):
        return '-'
    text = ' '.join(''.join(char if char.isprintable() else ' ' for char in text).split())
    return text or '-'


def check_origins(root, reported):
    """Promises:
    - Raise ``ValueError`` unless each reported path exactly matches the requested absolute path under
      the checkout root. Compare paths without resolving links.
    """
    root = Path(root)
    for requested, found in reported:
        if (not isinstance(found, str) or found != requested or not Path(requested).is_absolute()
                or not Path(requested).is_relative_to(root)):
            raise ValueError('a native test or guarded source resolved outside the requested origin')


def _case_name(case):
    return isinstance(case, str) and bool(case) and case.isprintable() and not case.isspace() \
        and len(case) <= 2048 and '::' not in case


def validate_report(report, request, expected, bound, runtime, *, backend, refusals=None):
    """Return normalized evidence only when the report dictionary matches the bound request.

    ``report`` holds ``commit``, ``runtime``, ``error``, ``files``, ``rows`` and ``skips`` (``parse_lines`` gives it).
    ``expected`` is the runtime the identity measured, in the report's own form; ``bound`` is the driver and setup
    binding and ``runtime`` the identity the evidence carries. ``request`` holds ``commit``, ``root`` and ``files``
    (dictionaries with ``path`` and ``absolute``).

    Promises:
    - Refuse a report of another commit, runtime or file, a repeated or foreign case, and a malformed row.
    - Refuse a skip of a case that is not ``incomplete``, a second skip of a case, and a malformed skip; give each
      file's ``skips`` as ``{case: {'kind', 'reason', 'where'}}``, ``reason`` None for ``-`` and ``where`` ``mark``,
      a line number or None.
    - A planned case with no row, and a requested file with no result or an empty plan, are failed.
    """
    refusals = refusals or {}
    if not isinstance(report, dict) or set(report) != {'commit', 'runtime', 'files', 'rows', 'skips', 'error'}:
        raise ValueError('invalid native report')
    if report['error'] is not None:
        raise ValueError(refusals.get(report['error'], 'the native driver refused the request'))
    if report['commit'] != request['commit'] or report['runtime'] != expected:
        raise ValueError('the native report has foreign runtime or acquisition evidence')
    wanted = {item['path']: item for item in request['files']}
    if not isinstance(report['files'], dict) or not set(report['files']) <= set(wanted):
        raise ValueError('the native report names a foreign test file')
    check_origins(request['root'], [(wanted[name]['absolute'], entry.get('origin'))
                                    for name, entry in report['files'].items()])
    for entry in report['files'].values():
        planned = entry['planned']
        if not isinstance(planned, list) or not all(_case_name(case) for case in planned) \
                or len(set(planned)) != len(planned):
            raise ValueError('the native driver did not plan distinct cases for each requested file')
    rows = {}
    for row in report['rows']:
        if (not isinstance(row, dict) or set(row) != {'file', 'case', 'outcome', 'seconds'}
                or row['file'] not in report['files'] or row['outcome'] not in OUTCOMES
                or type(row['seconds']) not in (int, float) or not math.isfinite(row['seconds'])
                or row['seconds'] < 0):
            raise ValueError('invalid native case outcome')
        key = (row['file'], row['case'])
        if key in rows or row['case'] not in report['files'][row['file']]['planned']:
            raise ValueError('the native report repeats a case or names a foreign case')
        rows[key] = row
    skips = {}
    for skip in report['skips']:
        key = (skip.get('file'), skip.get('case')) if isinstance(skip, dict) else None
        where = skip.get('where') if key else None
        if (key is None or set(skip) != {'file', 'case', 'kind', 'reason', 'where'} or key in skips
                or rows.get(key, {}).get('outcome') != 'incomplete' or skip['kind'] not in SKIP_KINDS
                or not isinstance(skip['reason'], str) or not skip['reason'] or not skip['reason'].isprintable()
                or not isinstance(where, str) or not (where in ('mark', '-') or where.isascii() and where.isdigit() and int(where) > 0)):
            raise ValueError('the native report has a malformed skip or one for a case that is not incomplete')
        skips[key] = {'kind': skip['kind'], 'reason': None if skip['reason'] == '-' else skip['reason'],
                      'where': None if where == '-' else where if where == 'mark' else int(where)}
    files = {}
    for name in wanted:
        entry = report['files'].get(name)
        if entry is None:
            files[name] = {'collected': [], 'outcomes': {}, 'skips': {}}  # no result for a requested file: it fails
            continue
        planned = entry['planned']
        outcomes = {}
        for case in planned:
            row = rows.get((name, case))
            kind = row['outcome'] if row else 'failed'  # a planned case that never reported failed
            outcomes[case] = {'passed': kind == 'passed', 'failed': kind == 'failed',
                              'incomplete': kind == 'incomplete', 'duration': float(row['seconds']) if row else 0.0}
        files[name] = {'collected': planned, 'outcomes': outcomes,
                       'skips': {case: skip for (path, case), skip in skips.items() if path == name}}
    return {'backend': backend, 'runtime': runtime, **bound, 'files': files}


# ---------------------------------------------------------------------------
# One launch
# ---------------------------------------------------------------------------


def acquisition(root, config, plugin, runtime, *, bridge, driver=None):
    """Read the committed inputs every launch binds: the commit, the tracked list, the driver and the setup.

    ``runtime`` holds the identity's ``launch_sha256``, ``process_sha256``, ``bridge_sha256`` and ``driver_sha256``; each committed
    file must have exactly those bytes. Returns ``(commit, tracked, driver path, setup path, setup bytes,
    verified)`` where ``verified`` is the set of tracked names to check again after the run. A row with no ``driver``
    (pytest, which selects and reports for itself) has no driver, setup or ``driver_sha256``: those come back as
    ``None``, ``None`` and ``b''``.

    Promises:
    - Bind the runner and configured inputs to the committed checkout and measured runtime.
    - Refuse a missing commit, changed committed input or mismatched runner digest.
    """
    commit = trees.verify_revision(root, 'HEAD')
    if commit is None:
        raise ValueError('a native plugin requires a committed checkout')
    tracked = trees.list_revision(root, commit)
    _, bridge_bytes = committed_file(root, tracked, tool_file(config, bridge))
    _, launch_bytes = committed_file(root, tracked, tool_file(config, LAUNCH_PATH))
    _, process_bytes = committed_file(root, tracked, tool_file(config, PROCESS_PATH))
    found = [(bridge_bytes, 'bridge_sha256'), (launch_bytes, 'launch_sha256'), (process_bytes, 'process_sha256')]
    verified = {tool_file(config, bridge), tool_file(config, LAUNCH_PATH), tool_file(config, PROCESS_PATH)}
    for name in runtime.get('project_inputs', ()):
        committed_file(root, tracked, name)
        verified.add(name)
    driver_path = setup_path = None
    setup_bytes = b''
    if driver is not None:
        setup = config['plugins'][plugin]['setup']
        driver_path, driver_bytes = committed_file(root, tracked, tool_file(config, driver))
        setup_path, setup_bytes = committed_file(root, tracked, setup)
        found.append((driver_bytes, 'driver_sha256'))
        verified |= {tool_file(config, driver), setup}
    for data, key in found:
        if hashlib.sha256(data).hexdigest() != runtime[key]:
            raise ValueError('the native runner differs from its measured identity')
    return commit, tracked, driver_path, setup_path, setup_bytes, verified


def _check_batch(paths):
    if not paths or len(paths) > FILE_LIMIT or len(set(paths)) != len(paths):
        raise ValueError('a native plugin requires a bounded batch of distinct files')


def check_scope(paths, config, plugin):
    """Check that every path is a distinct test file of the plugin's configured scope."""
    _check_batch(paths)
    scope = config['plugins'][plugin]['tests'].rstrip('/') + '/'
    for name in paths:
        if (not isinstance(name, str)
                or test_graph_paths.test_plugin(name, {'testsPrefix': config.get('testsPrefix', scope), 'plugins': config['plugins']}) != plugin):
            raise ValueError('a native test lies outside its configured scope')


def check_after(root, commit, tracked, verified, measure, runtime):
    """Check that the commit, the runtime and every verified input are as they were before the run.

    Promises:
    - Refuse a changed HEAD, runtime identity or verified committed input.
    """
    if trees.verify_revision(root, 'HEAD') != commit or measure() != runtime:
        raise ValueError('the native acquisition or runtime changed during execution')
    for name in sorted(verified):
        committed_file(root, tracked, name)


@dataclass
class Launch:
    """One launch's bound inputs: what ``begin`` read and what ``finish`` checks again."""

    language: str
    root: Path
    config: dict
    paths: tuple
    runtime: dict
    commit: str
    tracked: dict
    driver_path: Path
    setup_path: Path
    setup_bytes: bytes
    verified: set
    measure: object
    bound: dict = field(default_factory=dict)

    def files(self, names=None):
        """Return ``[(name, path)]`` for tracked test files (all requested ones by default) and verify each."""
        found = []
        for name in self.paths if names is None else names:
            found.append((name, committed_file(self.root, self.tracked, name)[0]))
            self.verified.add(name)
        return found

    def request(self, files):
        """Return the request ``validate_report`` binds for ``[(name, path)]``."""
        return {'commit': self.commit, 'root': str(self.root),
                'driver': str(self.driver_path), 'setup': str(self.setup_path),
                'files': [{'path': name, 'absolute': str(path)} for name, path in files]}


def begin(language, root, paths, config, identity, *, bridge, driver=None, precheck=None):
    """Start one test launch for the given checkout, paths and runner configuration.

    Promises:
    - Run the optional checkout check before measuring runtime identity.
    - Check the plugin's file scope for a row with a driver. For a row without a
      driver, require a bounded batch of distinct paths and omit driver and setup bindings.
    - Return a ``Launch`` with the committed inputs and runtime identity for later verification.
    """
    root, paths = Path(root).resolve(), tuple(paths)
    if precheck is not None:
        precheck(root)
    runtime = identity(root, config=config)
    if driver is None:
        _check_batch(paths)
    else:
        check_scope(paths, config, language)
    commit, tracked, driver_path, setup_path, setup_bytes, verified = acquisition(
        root, config, language, runtime, bridge=bridge, driver=driver)
    launch = Launch(language, root, config, paths, runtime, commit, tracked, driver_path, setup_path, setup_bytes,
                    verified, lambda: identity(root, config=config))
    if driver is not None:
        launch.bound = {'driver': {'path': tool_file(config, driver), 'sha256': runtime['driver_sha256']},
                        'setup': {'path': config['plugins'][language]['setup'],
                                  'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    return launch


def finish(launch, report, request, expected, *, refusals=None):
    """Validate a report, check the launch's inputs again, and return ``(status, verified evidence)``."""
    evidence = validate_report(report, request, expected, launch.bound, launch.runtime, backend=launch.language,
                               refusals=refusals)
    check_after(launch.root, launch.commit, launch.tracked, launch.verified, launch.measure, launch.runtime)
    return failed(evidence), evidence


def failed(evidence):
    """Return the exit status of verified native evidence.

    Promises:
    - Return 1 if any case failed or any requested file has no cases, and 0 otherwise.
    """
    return int(any(not file['collected'] or any(result['failed'] for result in file['outcomes'].values())
                   for file in evidence['files'].values()))


def case_outcomes(outcomes):
    """Map verified native case flags to the outcome names the graph records.

    Promises:
    - Map a failure to ``failed``, an incomplete-only case to ``skipped`` and a pass to ``passed``.
    """
    mapped = {}
    for name, result in outcomes.items():
        if result['failed']:
            mapped[name] = 'failed'
        elif result['incomplete']:
            mapped[name] = 'skipped'
        else:
            mapped[name] = 'passed' if result['passed'] else 'failed'
    return mapped


def skip_details(path, file):
    """Return ``{path::case: detail}`` for every skipped case of one verified file, in the form the graph saves.

    Promises:
    - Give each ``incomplete`` case that did not fail its kind, a reason cut to ``REASON_LIMIT`` and its source: a
      ``mark`` skip ran at phase ``setup`` with the source ``{'kind': 'mark'}``, any other at phase ``call`` with
      ``{'kind': 'call', 'path'[, 'line']}``; a case the driver gave no skip line saves reason and source None.
    """
    details = {}
    for case, result in file['outcomes'].items():
        if result['failed'] or not result['incomplete']:
            continue
        skip = file.get('skips', {}).get(case)
        if skip is None:
            detail = {'outcome': 'skipped', 'phase': None, 'reason': None, 'source': None}
        else:
            where = skip['where']
            source = ({'kind': 'mark'} if where == 'mark' else
                      {'kind': 'call', 'path': path, **({} if where is None else {'line': where})})
            reason = skip['reason'] if skip['reason'] is None else skip['reason'][:REASON_LIMIT]
            detail = {'outcome': skip['kind'], 'phase': 'setup' if where == 'mark' else 'call', 'reason': reason,
                      'source': source}
        details[f'{path}::{case}'] = detail
    return details


def with_skips(path, result, details):
    """Add a file's saved skips to ``result`` when ``details`` describes every skipped case of ``path``.

    Promises:
    - Add ``skips`` (the details of ``path``'s cases) only when they name exactly ``result['skipped']`` cases in
      the shape the graph saves; return ``result``.
    """
    skips = {node: detail for node, detail in details.items() if node.split('::', 1)[0] == path}
    if result['skipped'] and store.valid_skips(path, skips, result['skipped']):
        result['skips'] = skips
    return result


def fold(raw):
    """Fold verified cases per file and keep any observation attached to that file.

    Promises:
    - Apply the graph's file classification with incomplete-only native cases counted as skips, and save each
      skipped case's details (``skip_details``).
    """
    from ..core.status import classify_file  # noqa: PLC0415
    rows = {}
    for path, file in raw['files'].items():
        row = classify_file(file['collected'], case_outcomes(file['outcomes']))
        row['seconds'] = sum(outcome['duration'] for outcome in file['outcomes'].values())
        if 'observation' in file:
            row['observation'] = file['observation']
        rows[path] = with_skips(path, row, skip_details(path, file))
    return rows, ''


# ---------------------------------------------------------------------------
# The runner interface
# ---------------------------------------------------------------------------


def interface(identity, run, **names):
    """Return the runner module's names (``languages/__init__.py`` describes them) for a native runner.

    ``identity(root, *, config)`` and ``run(root, paths, *, config, **options)`` are the
    runner's own. ``fold`` defaults to the shared one here; ``names`` replaces or adds any of them (the progress
    classes of a runner that reports live).

    Promises:
    - Return the supplied identity and run functions with shared native runner defaults.
    """

    def fold_of(root, paths, status, raw, *, config, **options):
        return fold(raw)

    return {'reports_runtime': True, 'live_progress': False, 'identity': identity, 'run': run, 'fold': fold_of, **names}
