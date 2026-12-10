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
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .contained import path_has_link
from .encoder import encode_display
from .interpreter import is_tracked_program, load_local_env, validate_local_env_keys
from .lock import HandoffLock
from .shared import LifecycleError, LockHeld

_NAMES = {
    'interpreters': {'python', 'node', 'julia', 'r', 'matlab'},
    'compilers': {'cc', 'cxx', 'fc', 'java', 'javac', 'rustc', 'cargo'},
    'folders': {'code', 'run', 'packages', 'scratch', 'durable'},
    'settings': {'CAIRN_JUNIT', 'CAIRN_GSON', 'CAIRN_JULIA_DEPOT', 'CAIRN_R_LIBRARY', 'CAIRN_CARGO_HOME'},
}
_PREFIXES = ('AKIA', 'ASIA', 'ghp_', 'gho_', 'ghs_', 'ghu_', 'github_pat_', 'xox', 'glpat-', 'sk-')


def _refuse(section, name):
    raise LifecycleError(f'Invalid {encode_display(str(section))} entry {encode_display(str(name))}; check its shape and path.')


def _credential_text(text, pattern):
    if not isinstance(text, str) or not re.fullmatch(pattern, text):
        return False
    if text.startswith(_PREFIXES):
        return False
    for run in re.findall(r'[A-Za-z0-9]{20,}', text):
        if any(c.isupper() for c in run) and any(c.islower() for c in run) and any(c.isdigit() for c in run):
            return False
    return True


def _path(value, root, section, name, *, folder=False, allow_tracked=False):
    if not isinstance(value, str) or not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        _refuse(section, name)
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts or (folder and (':' in value or ':' in str(root))):
        _refuse(section, name)
    try:
        base = root.resolve()
        target = path.resolve()
        if path.is_relative_to(base) or target.is_relative_to(base):
            if allow_tracked and path.is_relative_to(base) and is_tracked_program(root, path):
                return None
            _refuse(section, name)
        if folder and (target == Path(target.anchor) or target == Path.home().resolve()):
            _refuse(section, name)
    except (OSError, RuntimeError, ValueError):
        _refuse(section, name)
    return path


def _validate(root, section, name, value, *, reading=False):
    if section not in (*_NAMES, 'credentials') or not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,63}', name):
        _refuse(section, name)
    if section in _NAMES and name not in _NAMES[section]:
        _refuse(section, name)
    if value == {'not_used': True}:
        return 'settled'
    if section in ('interpreters', 'compilers'):
        if not isinstance(value, dict) or set(value) != {'path', 'version'}:
            _refuse(section, name)
        version = value['version']
        if not isinstance(version, str) or len(version) > 64 or not version.isprintable():
            _refuse(section, name)
        path = _path(value['path'], root, section, name, allow_tracked=reading)
        return 'settled' if path is not None and path.is_file() and os.access(path, os.X_OK) else 'stale'
    if section in ('folders', 'settings'):
        path = _path(value, root, section, name, folder=True)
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
    validate_local_env_keys(data, encode_display(str(cfg)))
    result = {}
    for section, entries in data.items():
        if section == 'interpreter':
            continue
        if not isinstance(entries, dict):
            raise LifecycleError(f'Invalid {encode_display(section)} section; expected an object.')
        result[section] = {}
        for name, value in entries.items():
            status = _validate(root, section, name, value, reading=True)
            entry = {'value': value, 'state': status}
            if section in ('interpreters', 'compilers') and status == 'stale':
                entry = {'value': None, 'state': status, 'recorded': value}
            result[section][name] = entry
    return result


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
        raise LifecycleError('No environment record exists; run python install/scaffold.py --target . to record the interpreter.')
    if state != 'parsed':
        raise LifecycleError('Git interpreter binding is not a regular file.')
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
        cfg, state, data = load_local_env(root)
        if state != 'parsed':
            raise LifecycleError('Environment record disappeared or is not a regular file; reinstall Cairn.')
        validate_local_env_keys(data, encode_display(str(cfg)))
        read_environment(root)
        entries = data.setdefault(section, {})
        if name in entries and not replace:
            raise LifecycleError(f'{encode_display(section)} entry {encode_display(name)} already exists; pass --replace to change it.')
        old = entries.get(name)
        shown = encode_display(json.dumps({'old': old, 'new': value}, ensure_ascii=True))
        print(f'Environment {encode_display(section)}.{encode_display(name)} before: {shown}')
        entries[name] = value
        if path_has_link(cfg):
            raise LifecycleError('Environment record path contains a link; refusing to write.')
        tmp = cfg.with_name('.local-env-' + os.urandom(8).hex())
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(data, stream, indent=2, ensure_ascii=True)
                stream.write('\n')
            os.replace(tmp, cfg)
        finally:
            if tmp.exists():
                tmp.unlink()
        print(f'Environment {encode_display(section)}.{encode_display(name)} after: {shown}')
    finally:
        lock.release()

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
        text = bytes(output).decode('utf-8', 'replace').strip()
        if process.returncode or not text:
            return None, 'version query failed'
        return text, None


def environment_summary(root: Path) -> str:
    """Summarize recorded environment states without running programs.

    Promises:
    - Inspect recorded paths and return counts of settled, stale and unsettled entries.
    """
    sections = read_environment(root)
    settled = sum(entry['state'] == 'settled' for values in sections.values() for entry in values.values())
    stale = sum(entry['state'] == 'stale' for values in sections.values() for entry in values.values())
    unsettled = sum(len(names - sections.get(section, {}).keys()) for section, names in _NAMES.items())
    return f'environment: {settled} settled, {stale} stale, {unsettled} unsettled'


def check_environment(root: Path, *, versions: bool = False) -> None:
    """Report recorded states and unsettled entries without changing the record.

    Promises:
    - Run no recorded program unless versions is true; report stale and unsettled entries.
    - Limit requested version queries to fixed arguments, 30 seconds and 4 KB output.
    """
    try:
        sections = read_environment(root)
        print(environment_summary(root))
        for section, names in _NAMES.items():
            for name in sorted(names - sections.get(section, {}).keys()):
                print(f'{section}.{name}: unsettled')
        for section, entries in sections.items():
            for name, entry in sorted(entries.items()):
                status = entry['state']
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
    except LifecycleError as exc:
        print('environment check could not inspect the record: ' + encode_display(str(exc)))
