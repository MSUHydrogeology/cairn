# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Read and update the per-worktree environment record.

Promises:
- Validate environment entries on reading and writing, and report stale paths.
- Preserve the interpreter and concurrent entries when updating a record.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .contained import path_has_link, read_regular_bytes, write_replacing
from .encoder import encode_display, encode_display_path
from .interpreter import check_interpreter_path, is_tracked_program, load_local_env, validate_local_env_keys
from .lock import HandoffLock
from .shared import LifecycleError, LockHeld, tool_folder

_NAMES = {
    'interpreters': {'python', 'node', 'julia', 'r', 'matlab'},
    'compilers': {'cc', 'cxx', 'fc', 'java', 'javac', 'rustc', 'cargo'},
    'folders': {'code', 'run', 'packages', 'scratch', 'durable'},
    'settings': {'CAIRN_JUNIT', 'CAIRN_GSON', 'CAIRN_JULIA_DEPOT', 'CAIRN_CARGO_HOME'},
}
_DESCRIPTIONS = {
    'folders': {
        'code': "The folder that holds this project's checkouts and the other code repositories it uses. Give a folder outside this checkout, such as F:/code.",
        'run': 'Where model runs read inputs and write working files, such as /data/ana/runs/modflow.',
        'packages': "Where the project's package environments live, such as /home/ana/envs for virtual environments, Conda environments, Julia depots and R libraries.",
        'scratch': 'Temporary files that anyone may delete at any time, such as /scratch/ana/modflow.',
        'durable': 'Outputs to keep, such as results, figures and archives in /data/ana/results/modflow.',
    },
    'settings': {
        'CAIRN_JUNIT': 'The JUnit jar used by the Java tests, such as /opt/junit/junit-platform-console-standalone.jar.',
        'CAIRN_GSON': 'The Gson jar used by the Java tests, such as /home/ana/.local/share/gson/gson.jar.',
        'CAIRN_JULIA_DEPOT': 'The Julia depot used by the Julia tests, such as /home/ana/envs/julia-depot.',
        'CAIRN_CARGO_HOME': "Cargo's home used by the Rust tests, such as /home/ana/envs/cargo.",
    },
}
_SETTINGS_FILE = 'dev/environment_settings.json'
_SETTINGS_LIMIT = 64 * 1024
_SETTING_NAME = r'(?!CAIRN_)[A-Z][A-Z0-9_]{0,63}'
_SETTING_VARIABLE = 'CAIRN_SETTING_'
_NO_RECORD = 'No environment record exists. Run python dev/tools/session.py environment init to preview it.'
_PREFIXES = ('AKIA', 'ASIA', 'ghp_', 'gho_', 'ghs_', 'ghu_', 'github_pat_', 'xox', 'glpat-', 'sk-')


def _refuse(section, name, reason='the value has an invalid shape. Check the entry and try again.'):
    raise LifecycleError(f'Invalid {encode_display(str(section))} entry {encode_display(str(name))}: {reason}')


def _credential_text(text, pattern):
    if not isinstance(text, str) or not re.fullmatch(pattern, text):
        return False
    if text.startswith(_PREFIXES):
        return False
    for run in re.findall(r'[A-Za-z0-9]{20,}', text):
        if any(c.isupper() for c in run) and any(c.islower() for c in run) and any(c.isdigit() for c in run):
            return False
    return True


def _list_refusal(reason):
    raise LifecycleError(f'{_SETTINGS_FILE} is not usable: {encode_display(reason)}. Fix the file and try again.')


def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError('a name appears twice')
        seen[key] = value
    return seen


def declared_settings(root: Path):
    """Return the project's declared settings as ``{name: (kind, description)}``.

    Promises:
    - Read ``dev/environment_settings.json`` with ``read_regular_bytes`` (a regular file, no link, no change during
      the read, at most 64 KiB), as UTF-8 JSON with no duplicate names.
    - Accept at most 64 names that match one shared rule, none starting ``CAIRN_``; a kind of ``path`` or ``text``;
      and a one-line printable description of at most 200 characters.
    - Return no settings for an absent file; raise one ``LifecycleError`` naming the file for a malformed one.
    """
    try:
        raw = read_regular_bytes(Path(root) / _SETTINGS_FILE, _SETTINGS_LIMIT, root=Path(root))
    except FileNotFoundError:
        return {}
    except (OSError, LifecycleError):
        _list_refusal('it is not a regular file of at most 64 KiB that stayed unchanged while read')
    try:
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=_no_duplicates)
    except (ValueError, RecursionError):
        _list_refusal('it is not UTF-8 JSON without repeated names')
    if not isinstance(data, dict) or len(data) > 64:
        _list_refusal('use one object with at most 64 names')
    result = {}
    for name, entry in data.items():
        if not re.fullmatch(_SETTING_NAME, name):
            _list_refusal('a name must be capital letters, digits and underscores, start with a letter, '
                          'and not start with CAIRN_')
        if not isinstance(entry, dict) or set(entry) != {'kind', 'description'}:
            _list_refusal(f'{name} needs exactly a kind and a description')
        kind, description = entry['kind'], entry['description']
        if kind not in ('path', 'text'):
            _list_refusal(f'{name} kind must be path or text')
        if not isinstance(description, str) or not 1 <= len(description) <= 200 or not description.isprintable():
            _list_refusal(f'{name} description must be one printable line of 1 to 200 characters')
        result[name] = (kind, description)
    return result


def _project_check(root, name, value, kind, *, reading=False):
    """Validate a declared ``path`` or ``text`` value and return its state (a bad value is stale on reading)."""
    try:
        if not isinstance(value, str) or not value.isprintable() or not _credential_text(value, r'.{1,1024}'):
            _refuse('settings', name, 'give one printable line of at most 1,024 characters that is not shaped like a '
                    'credential; record credentials under credentials')
        if kind == 'text':
            return 'settled'
        path = _path(value, root, 'settings', name)
        return 'settled' if path.is_file() or path.is_dir() else 'stale'
    except LifecycleError:
        if reading:
            return 'stale'
        raise


def project_setting_variables(root: Path):
    """Return ``{'CAIRN_SETTING_<NAME>': value}`` for each settled declared setting.

    Promises:
    - Include only declared entries that are settled and hold a string; skip ``not_used`` markers, unsettled, stale
      and undeclared entries without raising for them.
    - Raise the list's one refusal when the declared list is malformed.
    """
    declared = declared_settings(root)
    if not declared:
        return {}
    recorded = read_environment(Path(root)).get('settings', {})
    return {f'{_SETTING_VARIABLE}{name}': entry['value'] for name, entry in recorded.items()
            if name in declared and entry['state'] == 'settled' and isinstance(entry['value'], str)}


def folder_refusal(value, root: Path, *, separator=os.pathsep, windows=os.name == 'nt') -> str | None:
    """Return the reason a folder or setting path cannot be recorded.

    Promises:
    - Reject control characters, network and device path prefixes, path-list
      separators, and Windows drive-relative paths or extra colons before file
      access. Reject relative paths and parent steps before resolving.
    - Reject a checkout path that contains the path-list separator before or after resolving.
    - Reject paths inside the checkout, the filesystem root or the home folder.
      Leave existence to the caller.
    """
    if not isinstance(value, str) or not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        return 'Give a nonempty path without control characters.'
    if len(value) > 1 and value[0] in '/\\' and value[1] in '/\\':
        return 'Use a local path without a network-share or device prefix.'
    if separator in value:
        return 'Give one path without the path-list separator.'
    checkout_separator = 'This path cannot be recorded here because the checkout path contains the path-list separator.'
    if separator in str(root):
        return checkout_separator
    if windows:
        drive = re.match(r'^[A-Za-z]:', value)
        if ':' in value[2 if drive else 0:]:
            return 'Use a colon only after the drive letter.'
        if drive and value[2:3] not in ('/', '\\'):
            return 'Use an absolute drive path, such as F:/code.'
    path = Path(value)
    if not path.is_absolute():
        return 'Use an absolute drive path, such as F:/code.' if windows else 'Use an absolute path.'
    if '..' in path.parts:
        return 'Remove the parent-folder step (..).'
    try:
        base = root.resolve()
        if separator in str(base):
            return checkout_separator
        target = path.resolve()
        if path.is_relative_to(root) or path.is_relative_to(base) or target.is_relative_to(base):
            return 'Choose a path outside the checkout.'
        if target == Path(target.anchor) or target == Path.home().resolve():
            return 'Choose a path other than the filesystem root or home folder.'
    except (OSError, RuntimeError, ValueError):
        return 'Use an absolute path that the operating system can resolve.'
    return None


def _path(value, root, section, name, *, reading=False):
    if section in ('folders', 'settings'):
        refusal = folder_refusal(value, root)
        if refusal:
            _refuse(section, name, refusal)
        return Path(value)
    if not isinstance(value, str) or not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        _refuse(section, name, 'Give a nonempty path without control characters.')
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts:
        _refuse(section, name, 'Use an absolute path without a parent-folder step (..).')
    if section in ('interpreters', 'compilers'):
        if is_tracked_program(root, path):
            if reading:
                return None
            _refuse(section, name, 'Choose a program that Git cannot replace during checkout.')
    else:
        try:
            base = root.resolve()
            target = path.resolve()
        except (OSError, RuntimeError, ValueError):
            _refuse(section, name, 'Use an absolute path that the operating system can resolve.')
        if path.is_relative_to(base) or target.is_relative_to(base):
            _refuse(section, name, 'Choose a path outside the checkout.')
    return path


def _validate(root, section, name, value, *, reading=False, declared=None):
    if section not in (*_NAMES, 'credentials') or not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,63}', name):
        _refuse(section, name)
    project = section == 'settings' and name not in _NAMES['settings']
    if section in _NAMES and name not in _NAMES[section] and not project:
        _refuse(section, name)
    if project:
        declared = declared_settings(root) if declared is None else declared
        if name not in declared:
            if reading:
                return 'undeclared'
            _refuse(section, name, f'the name is not declared in {_SETTINGS_FILE}. Declare it there first.')
        if value == {'not_used': True}:
            return 'settled'
        return _project_check(root, name, value, declared[name][0], reading=reading)
    if value == {'not_used': True}:
        return 'settled'
    if section in ('interpreters', 'compilers'):
        if not isinstance(value, dict) or set(value) != {'path', 'version'}:
            _refuse(section, name)
        version = value['version']
        if not isinstance(version, str) or len(version) > 64 or not version.isprintable():
            _refuse(section, name)
        path = _path(value['path'], root, section, name, reading=reading)
        return 'settled' if path is not None and path.is_file() and os.access(path, os.X_OK) else 'stale'
    if section in ('folders', 'settings'):
        path = _path(value, root, section, name)
        return 'settled' if (path.is_dir() if section == 'folders' else path.is_file() or path.is_dir()) else 'stale'
    if not isinstance(value, dict):
        _refuse(section, name)
    if set(value) == {'env'}:
        if not _credential_text(value['env'], r'[A-Z_][A-Z0-9_]{0,63}'):
            _refuse(section, name)
    elif set(value) == {'service', 'account'}:
        if not all(_credential_text(value[k], r'[A-Za-z0-9._-]{1,64}') for k in ('service', 'account')):
            _refuse(section, name)
    elif set(value) == {'file'}:
        _path(value['file'], root, section, name)
    else:
        _refuse(section, name)
    return 'settled'


def read_environment(root: Path):
    """Return validated section entries and their settled or stale state.

    Promises:
    - Read only the Git-administration record and refuse malformed entries.
    - Return each recorded value with its state, without running a program.
    """
    cfg, state, data = load_local_env(root)
    if state == 'missing':
        return {}
    if state != 'parsed':
        raise LifecycleError('Git interpreter binding is not a regular file.')
    return _environment_entries(root, cfg, data)


def _environment_entries(root, cfg, data):
    validate_local_env_keys(data, encode_display(str(cfg)))
    result = {}
    declared = None
    for section, entries in data.items():
        if section == 'interpreter':
            continue
        if not isinstance(entries, dict):
            raise LifecycleError(f'Invalid {encode_display(section)} section; expected an object.')
        result[section] = {}
        for name, value in entries.items():
            if section == 'settings' and name not in _NAMES['settings'] and declared is None:
                declared = declared_settings(root)
            status = _validate(root, section, name, value, reading=True, declared=declared)
            entry = {'value': value, 'state': status}
            if section in ('interpreters', 'compilers') and status == 'stale':
                entry = {'value': None, 'state': status, 'recorded': value}
            result[section][name] = entry
    return result


def _write_record(root, cfg, change, *, inspect_only=False):
    """Lock, re-read and apply a change to the same record, then replace it."""
    def check_path():
        if path_has_link(cfg):
            raise LifecycleError('The environment record path contains a link. Use a regular Git administration folder.')

    check_path()
    lock = HandoffLock(cfg.parent, 'environment', path=cfg.parent / 'environment.lock', mode=0o600)
    for attempt in range(300):
        try:
            lock.acquire()
            break
        except LockHeld:
            if attempt == 299:
                raise
            time.sleep(0.1)
    try:
        current, state, data = load_local_env(root, inspect_only=inspect_only)
        if current != cfg or state in ('skipped-no-worktree', 'skipped-not-root'):
            raise LifecycleError('The Git administration path changed. Run the command again.')
        data, result = change(state, data)
        if data is not None:
            check_path()
            contents = json.dumps(data, indent=2, ensure_ascii=True) + '\n'
            write_replacing(cfg, contents.encode('utf-8'), mode=0o600, before_replace=check_path)
        return result
    finally:
        lock.release()


def set_environment(root: Path, section: str, name: str, value, *, replace: bool = False):
    """Record one validated entry under a lock using an atomic replacement.

    Promises:
    - Refuse a missing record or an existing entry unless replacement is requested.
    - Preserve the interpreter and other entries; never write through a linked target.
    - Print the encoded old and new entries before and after the write.
    """
    _validate(root, section, name, value)
    cfg, state, _ = load_local_env(root)
    if state == 'missing':
        raise LifecycleError(_NO_RECORD)
    if state != 'parsed':
        raise LifecycleError('Git interpreter binding is not a regular file.')

    def change(current_state, data):
        if current_state != 'parsed':
            raise LifecycleError('The environment record disappeared or changed type. Run python dev/tools/session.py environment init to inspect the binding.')
        _environment_entries(root, cfg, data)
        entries = data.setdefault(section, {})
        if name in entries and not replace:
            raise LifecycleError(f'{encode_display(section)} entry {encode_display(name)} already exists; pass --replace to change it.')
        old = entries.get(name)
        shown = encode_display(json.dumps({'old': old, 'new': value}, ensure_ascii=True))
        print(f'Environment {encode_display(section)}.{encode_display(name)} before: {shown}')
        entries[name] = value
        return data, shown

    try:
        shown = _write_record(root, cfg, change)
    except OSError as exc:
        raise LifecycleError(f'Could not write {encode_display_path(cfg)}. Check access to Git administration.') from exc
    print(f'Environment {encode_display(section)}.{encode_display(name)} after: {shown}')


def _assert_binding_parent_writable(parent):
    """Check the cairn folder or, before creation, its Git administration parent."""
    try:
        try:
            mode = os.lstat(parent).st_mode
        except FileNotFoundError:
            parent = parent.parent
            mode = os.lstat(parent).st_mode
        if not stat.S_ISDIR(mode):
            raise LifecycleError('The environment record needs a regular Git administration folder.')
        flags = os.W_OK | os.X_OK
        if os.access in os.supports_effective_ids:
            try:
                accessible = os.access(parent, flags, effective_ids=True)
            except NotImplementedError:
                accessible = os.access(parent, flags)
        else:
            accessible = os.access(parent, flags)
    except OSError as exc:
        raise LifecycleError('Could not inspect the environment record folder. Check access to Git administration.') from exc
    if not accessible:
        raise LifecycleError(f'{encode_display_path(parent)} is not writable and searchable. Check its permissions.')


def write_binding(root: Path, interpreter: str, *, replace=False, dry_run=False) -> tuple[Path, str]:
    """Install a worktree's interpreter binding or report its existing status.

    Promises:
    - Require an executable path that Git cannot replace. Refuse linked or
      non-regular record paths and write only under the exact worktree's Git
      administration, under a lock and by atomic replacement.
    - Replace only the interpreter key. Refuse to replace invalid JSON or a record
      with unknown keys. Leave files untouched in dry-run mode.
    - Return the path and installed, dry-run, skipped-exists, skipped-not-root or
      skipped-no-worktree for the installer report.
    """
    cfg, state, _ = load_local_env(root, inspect_only=True)
    if state in ('skipped-no-worktree', 'skipped-not-root'):
        return cfg, state
    shown_cfg = encode_display_path(cfg)
    if check_interpreter_path(interpreter, shown_cfg) == 'absent':
        raise LifecycleError('The selected Python is missing. Run environment init with an installed Python.')
    if is_tracked_program(root, Path(interpreter)):
        raise LifecycleError('Git tracks part of the selected Python or its environment. Run environment init with a Python that Git cannot replace.')

    def change(current_state, data):
        if current_state == 'non-regular':
            raise LifecycleError(f'{shown_cfg} is not a regular file. Move it aside and run environment init again.')
        if current_state == 'present':
            return None, 'skipped-exists'
        if current_state == 'parsed':
            try:
                validate_local_env_keys(data, shown_cfg)
            except LifecycleError as exc:
                raise LifecycleError(
                    f'{exc} To start a new record, delete {shown_cfg}, then run '
                    'python dev/tools/session.py environment init.'
                ) from exc
        else:
            data = {}
        data['interpreter'] = interpreter
        return data, 'installed'

    if state == 'non-regular':
        change(state, None)
    if state == 'present' and not replace:
        return cfg, 'skipped-exists'
    _assert_binding_parent_writable(cfg.parent)
    if replace and state == 'present':
        _, current_state, data = load_local_env(root)
        change(current_state, data)
    if dry_run:
        return cfg, 'dry-run'
    try:
        cfg.parent.mkdir(mode=0o700, exist_ok=True)
        if path_has_link(cfg):
            raise LifecycleError('The environment record path contains a link. Use a regular Git administration folder.')
        status = _write_record(root, cfg, change, inspect_only=not replace)
    except OSError as exc:
        raise LifecycleError(f'Could not write {shown_cfg}. Check access to Git administration.') from exc
    return cfg, status


def _shell_program(path: str) -> str:
    """Quote executable text and keep display-unsafe characters off the terminal."""
    shown = encode_display(path.replace('\\', '/')).replace(r'\x7c', '|')
    display_safe = shown == path.replace('\\', '/')
    if os.name == 'nt':
        if display_safe:
            return "& '" + path.replace("'", "''") + "'"
        raw = path.encode('utf-16-le', 'surrogatepass')
        units = ','.join(str(int.from_bytes(raw[index:index + 2], 'little'))
                         for index in range(0, len(raw), 2))
        return f'& (-join [char[]]({units}))'
    if display_safe:
        return shlex.quote(path)
    octal = ''.join(f'\\0{byte:03o}' for byte in os.fsencode(path))
    return f'"$(printf %b {shlex.quote(octal)})"'


def init_environment(root: Path, *, confirm=False, replace=False) -> int:
    """Preview or write a binding for the Python used to start this command.

    Promises:
    - Preview the destination, interpreter, link target when present, and the
      confirmation command without writing. Keep an existing record unless replacement is requested.
    - Return 0 on preview, create or keep, and 3 outside an exact worktree root.
      Raise LifecycleError on a refusal for the command to report as exit 1.
    """
    interpreter = os.path.abspath(sys.executable)
    cfg, status = write_binding(root, interpreter, replace=replace, dry_run=not confirm)
    if status in ('skipped-no-worktree', 'skipped-not-root'):
        print('Run python dev/tools/session.py environment init from the Git worktree root.', file=sys.stderr)
        return 3
    shown = encode_display_path(cfg)
    if status == 'skipped-exists':
        _, state, data = load_local_env(root)
        if state != 'parsed':
            raise LifecycleError('The environment record changed. Run the command again.')
        validate_local_env_keys(data, shown)
        value = data['interpreter']
        check = check_interpreter_path(value, shown)
        if check == 'absent':
            check = 'stale. Run environment init --replace to preview a new binding'
        elif is_tracked_program(root, Path(value)):
            check = 'tracked by Git. Run environment init --replace to preview a new binding'
        print(f'Kept {shown}. Recorded Python is {encode_display_path(value)} ({check}).')
        return 0
    if confirm:
        print(f'Wrote {shown}. Recorded Python is {encode_display_path(interpreter)}.')
        return 0
    print(f'Environment record will be written to {shown}.')
    print(f'Python as started: {encode_display_path(interpreter)}')
    try:
        target = Path(interpreter).resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise LifecycleError('Could not resolve the selected Python. Run the preview again from an installed Python.') from exc
    if target != Path(interpreter):
        print(f'Python link target: {encode_display_path(target)}')
    command = f'{_shell_program(interpreter)} dev/tools/session.py environment init --confirm'
    print(command + (' --replace' if replace else ''))
    return 0

_VERSION_ARGS = {
    'python': ('--version',), 'node': ('--version',), 'julia': ('--version',),
    'r': ('--version',), 'cc': ('--version',), 'cxx': ('--version',),
    'fc': ('--version',), 'java': ('-version',), 'javac': ('--version',),
    'rustc': ('--version',), 'cargo': ('--version',),
}


def _version(path, args):
    """Run a bounded version query without a shell or inherited secrets."""
    env = {'PATH': os.defpath}
    for name in ('SystemRoot', 'WINDIR'):
        if name in os.environ:
            env[name] = os.environ[name]
    with tempfile.TemporaryDirectory(prefix='cairn-version-') as cwd:
        try:
            process = subprocess.Popen([path, *args], cwd=cwd, env=env,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                start_new_session=(os.name == 'posix'))
        except OSError:
            return None, 'could not start'
        output = bytearray()

        def collect():
            while len(output) <= 4096:
                chunk = process.stdout.read(min(1024, 4097 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
        reader = threading.Thread(target=collect, daemon=True)
        reader.start()
        deadline = time.monotonic() + 30
        reason = None
        while process.poll() is None or reader.is_alive():
            if len(output) > 4096:
                reason = 'output exceeded 4 KB'
                break
            if time.monotonic() >= deadline:
                reason = 'timed out after 30 seconds'
                break
            reader.join(0.02)
        if len(output) > 4096:
            reason = 'output exceeded 4 KB'
        if reason:
            try:
                if os.name == 'posix':
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except (ProcessLookupError, PermissionError):
                pass
        process.wait()
        reader.join(timeout=1)
        if not reader.is_alive():
            process.stdout.close()
        if reason:
            return None, reason
        decoded = bytes(output).decode('utf-8', 'replace')
        text = decoded.strip()
        if process.returncode or not text:
            first_line = decoded.partition('\n')[0].strip()
            detail = encode_display(first_line)[:200] if first_line else 'no output on the first line'
            return None, (
                f'version query failed (exit {process.returncode}): {detail}. '
                'The check runs the program with only the system PATH and no activation. '
                "Record a program that runs that way, such as the environment's own "
                'python.exe. A .cmd or .bat launcher may need activation.'
            )
        return text, None


def environment_summary(root: Path) -> str:
    """Summarize recorded environment states without running programs.

    Promises:
    - Report a missing record or give counts of settled, stale and unsettled entries.
    """
    cfg, state, data = load_local_env(root)
    if state == 'missing':
        return 'environment: ' + _NO_RECORD
    if state != 'parsed':
        raise LifecycleError('Git interpreter binding is not a regular file.')
    return _summary_counts(root, _environment_entries(root, cfg, data))


def _summary_counts(root, sections) -> str:
    settled = sum(entry['state'] == 'settled' for values in sections.values() for entry in values.values())
    stale = sum(entry['state'] == 'stale' for values in sections.values() for entry in values.values())
    unsettled = sum(len(names - sections.get(section, {}).keys()) for section, names in _NAMES.items())
    unsettled += len(declared_settings(root).keys() - sections.get('settings', {}).keys())
    return f'environment: {settled} settled, {stale} stale, {unsettled} unsettled'


def check_environment(root: Path, *, versions: bool = False) -> None:
    """Report recorded states and unsettled entries without changing the record.

    Promises:
    - Report a missing record and explain unsettled folder and setting entries.
    - Run no recorded program unless versions is true; report stale and unsettled entries.
    - Limit requested version queries to fixed arguments, 30 seconds and 4 KB output.
    """
    try:
        cfg, state, data = load_local_env(root)
        if state == 'missing':
            print('environment: ' + _NO_RECORD)
            sections = {}
        elif state == 'parsed':
            sections = _environment_entries(root, cfg, data)
            print(_summary_counts(root, sections))
        else:
            raise LifecycleError('Git interpreter binding is not a regular file.')
        for section, names in _NAMES.items():
            for name in sorted(names - sections.get(section, {}).keys()):
                detail = _DESCRIPTIONS.get(section, {}).get(name, '')
                print(f'{section}.{name}: unsettled' + (f'. {detail}' if detail else ''))
        declared = declared_settings(root)
        for name in sorted(declared.keys() - sections.get('settings', {}).keys()):
            kind, description = declared[name]
            print(f'settings.{encode_display(name)}: unsettled ({kind}). {encode_display(description)}')
        for section, entries in sections.items():
            for name, entry in sorted(entries.items()):
                status = entry['state']
                if status == 'undeclared':
                    status = f'no longer declared in {_SETTINGS_FILE}'
                if versions and section in ('interpreters', 'compilers') and status == 'settled' and entry['value'] != {'not_used': True}:
                    args = _VERSION_ARGS.get(name)
                    if args is None:
                        status = 'version not checked'
                    else:
                        current = read_environment(root)[section][name]
                        if current['state'] != 'settled' or current['value'] != entry['value']:
                            status = 'stale'
                        else:
                            actual, error = _version(current['value']['path'], args)
                            if error:
                                status = error
                            else:
                                status = 'version matches' if actual.splitlines()[0].strip() == current['value']['version'] else 'version drift'
                                status += ': ' + encode_display(actual)
                print(f'{encode_display(section)}.{encode_display(name)}: {status}')
        print('A settled path exists and has the expected type. Check that it fits the project.')
    except LifecycleError as exc:
        print('environment check could not inspect the record: ' + encode_display(str(exc)))


def set_host(root: Path, remote_file: Path, name: str, host: dict, *, confirm: bool = False, replace: bool = False) -> None:
    """Preview or record an SSH host in the remote module's host file.

    Promises:
    - Without confirmation, print the destination and change no files.
    - Validate the staged host file with the remote module before atomic replacement.
    - Serialize writes, refuse linked targets and preserve existing hosts.
    """
    import stat
    import runpy

    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', name):
        raise LifecycleError('Host name is invalid; use letters, numbers, dots, underscores or hyphens.')
    if not isinstance(host, dict) or 'ssh' not in host or 'wsl' in host:
        raise LifecycleError('This command sets up SSH hosts; configure WSL hosts in the remote host file.')
    if not remote_file.is_file() or path_has_link(remote_file):
        raise LifecycleError('The remote module is not installed as a regular file; install it before setting a host.')
    try:
        source = remote_file.read_bytes()
        loader = runpy.run_path(str(tool_folder() / 'tool_startup.py'))['load_source']
        remote = loader('_cairn_remote_validator', str(remote_file), source)
    except (OSError, SyntaxError) as exc:
        raise LifecycleError('The remote module could not be loaded.') from exc
    raw_path = os.environ.get('CAIRN_REMOTES')
    target = Path(raw_path) if raw_path else Path.home() / '.cairn' / 'remotes.json'
    if not target.is_absolute() or '..' in target.parts or any(ord(c) < 32 or ord(c) == 127 for c in str(target)):
        raise LifecycleError('The remote host file must be an absolute path without parent traversal or control characters.')
    try:
        if target.is_relative_to(root.resolve()) or target.resolve().is_relative_to(root.resolve()) or path_has_link(target):
            raise LifecycleError('The remote host file must be outside the checkout and reached without links.')
    except (OSError, ValueError, RuntimeError) as exc:
        raise LifecycleError('The remote host file path could not be safely inspected.') from exc

    def existing():
        if path_has_link(target):
            raise LifecycleError('The remote host file path contains a link; refusing to write.')
        try:
            info = os.lstat(target)
        except FileNotFoundError:
            return {}
        if not stat.S_ISREG(info.st_mode):
            raise LifecycleError('The remote host file is not a regular file.')
        try:
            return remote.load_hosts(target)
        except (OSError, ValueError) as exc:
            raise LifecycleError('The existing remote host file is invalid: ' + encode_display(str(exc))) from exc

    def preview(hosts):
        old = hosts.get(name)
        shown = encode_display(json.dumps({'old': old, 'new': host}, ensure_ascii=True))
        print('Commits will be sent to ' + encode_display(str(host.get('ssh', ''))) +
              ', folder ' + encode_display(str(host.get('transfer', ''))) + '.')
        print('Host ' + encode_display(name) + ' before: ' + shown)
        return shown

    if not confirm:
        preview(existing())
        print('Pass --confirm to write this host.')
        return
    if not target.parent.exists():
        if raw_path or target.parent != Path.home() / '.cairn':
            raise LifecycleError('The remote host file parent is absent; create a regular parent folder first.')
        target.parent.mkdir(mode=0o700)
    lock = HandoffLock(target.parent, 'environment-host', path=target.parent / '.remotes.lock', mode=0o600)
    for attempt in range(300):
        try:
            lock.acquire()
            break
        except LockHeld:
            if attempt == 299:
                raise
            time.sleep(0.1)
    try:
        hosts = existing()
        if name in hosts and not replace:
            raise LifecycleError('Host ' + encode_display(name) + ' already exists; pass --replace to change it.')
        shown = preview(hosts)
        hosts[name] = host
        tmp = target.with_name('.remotes-' + os.urandom(8).hex())
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(hosts, stream, indent=2, ensure_ascii=True)
                stream.write('\n')
            try:
                remote.load_hosts(tmp)
            except (OSError, ValueError) as exc:
                raise LifecycleError('The host was not written: ' + encode_display(str(exc))) from exc
            existing()
            os.replace(tmp, target)
        finally:
            if tmp.exists():
                tmp.unlink()
        print('Host ' + encode_display(name) + ' after: ' + shown)
    finally:
        lock.release()
