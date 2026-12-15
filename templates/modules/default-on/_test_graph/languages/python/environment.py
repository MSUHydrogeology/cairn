# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Measure watched distributions without searching imports or importing them."""

import email.parser
import hashlib
import json
import re
import stat
import sys
import sysconfig
from pathlib import Path

_METADATA_LIMIT = 1024 * 1024
_VERSION = re.compile(r'[A-Za-z0-9][A-Za-z0-9.!+_-]{0,127}')


def _read_metadata(pathMetadata):
    if pathMetadata.is_symlink() or pathMetadata.is_junction():
        raise ValueError('linked distribution metadata')
    entry = pathMetadata.lstat()
    if not stat.S_ISREG(entry.st_mode) or entry.st_size > _METADATA_LIMIT:
        raise ValueError('unusable distribution metadata')
    with pathMetadata.open('rb') as handle:
        data = handle.read(_METADATA_LIMIT + 1)
    if len(data) > _METADATA_LIMIT:
        raise ValueError('oversize distribution metadata')
    return email.parser.HeaderParser().parsestr(data.decode('utf-8'), headersonly=True)


def _distribution_metadata(pathEntry, suffix):
    if pathEntry.is_symlink() or pathEntry.is_junction():
        raise ValueError('linked distribution metadata')
    if suffix == '.egg-info' and pathEntry.is_file():
        return _read_metadata(pathEntry)
    if not pathEntry.is_dir():
        raise ValueError('unusable distribution metadata')
    return _read_metadata(pathEntry / ('METADATA' if suffix == '.dist-info' else 'PKG-INFO'))


def measure(watched):
    """Return canonical interpreter installation roots and exact watched versions.

    No site search path participates. An absent name is distinct from invalid
    or ambiguous metadata, which refuses a measurement.

    Promises:
    - Watched versions come from the interpreter's installation scheme. Absence
      from all its roots is distinct from unreadable or ambiguous metadata.
    """
    versions = dict.fromkeys(sorted(watched))
    roots = set()
    if not versions:
        return {'roots': [], 'versions': versions}
    try:
        schemes = [sysconfig.get_default_scheme()]
        if sys.prefix == sys.base_prefix and 'deb_system' in sysconfig.get_scheme_names():
            # Debian system Python can load distribution-managed packages beside local installs.
            schemes.append('deb_system')
        for scheme in schemes:
            for key in ('purelib', 'platlib'):
                pathRoot = Path(sysconfig.get_path(key, scheme=scheme))
                if not pathRoot.is_absolute():
                    raise ValueError('non-absolute interpreter installation path')
                roots.add(pathRoot.resolve())
    except (OSError, RuntimeError, TypeError, UnicodeError) as error:
        raise ValueError('could not read watched distribution metadata') from error
    return measure_roots(versions, roots)


def measure_roots(watched, roots):
    """Read watched metadata in the supplied, already approved installation directories.

    Promises:
    - Use the same absence and ambiguity checks as the interpreter measurement.
    """
    versions = dict.fromkeys(sorted(watched))
    try:
        for pathRoot in sorted(roots):
            try:
                entries = list(pathRoot.iterdir())
            except FileNotFoundError:
                continue
            for pathEntry in entries:
                name = pathEntry.name.casefold()
                suffix = next((suffix for suffix in ('.dist-info', '.egg-info') if name.endswith(suffix)), '')
                if not suffix:
                    continue
                stem = name.removesuffix(suffix)
                name = next((name for name in versions if stem == name or stem.startswith(name + '-')), '')
                if not name:
                    continue
                metadata = _distribution_metadata(pathEntry, suffix)
                declared = metadata.get_all('Name', [])
                candidates = metadata.get_all('Version', [])
                if (metadata.defects or len(declared) != 1 or declared[0].casefold() != name
                        or len(candidates) != 1 or not _VERSION.fullmatch(candidates[0])):
                    raise ValueError(f'invalid metadata for {name}')
                if versions[name] is not None:
                    raise ValueError(f'ambiguous metadata for {name}')
                versions[name] = [candidates[0], str(pathRoot)]
    except (OSError, RuntimeError, TypeError, UnicodeError) as error:
        raise ValueError('could not read watched distribution metadata') from error
    return {'roots': sorted(str(pathRoot) for pathRoot in roots), 'versions': versions}


def identity(measurement):
    """Promises:
    - Return a stable SHA-256 fingerprint of the measured installation roots and watched versions,
      independent of dictionary key order.
    """
    return hashlib.sha256(json.dumps(measurement, sort_keys=True).encode('utf-8')).hexdigest()


def observe(watched):
    """Promises:
    - Return the installation measurement and the files and search paths of watched modules and
      submodules already loaded in this process, without importing them. Record a missing file as None.
    - Return None if the measurement fails or the process cannot read import origins.
    """
    try:
        measured = measure(watched)
        imports = {}
        for name, module in sys.modules.copy().items():
            if module is None or name.partition('.')[0] not in measured['versions']:
                continue
            pathFile = getattr(module, '__file__', None)
            imports[name] = {
                'file': None if pathFile is None else str(pathFile),
                'paths': [str(location) for location in getattr(module, '__path__', ())],
            }
        return {'measurement': measured, 'imports': imports}
    except (ValueError, TypeError, OSError, RuntimeError):
        return None


def check_observation(observation, measured):
    """Return a refusal reason unless this process measured and used the expected installation.

    Promises:
    - Refuse an observation that does not match the expected measurement or cannot verify watched import origins.
    """
    if not (isinstance(observation, dict) and set(observation) == {'measurement', 'imports'}
            and observation['measurement'] == measured and isinstance(observation['imports'], dict)):
        return 'watched distribution identity could not be verified'
    for name, origins in observation['imports'].items():
        name = name.partition('.')[0]
        installed = measured['versions'].get(name)
        if not (installed and isinstance(origins, dict) and set(origins) == {'file', 'paths'}
                and isinstance(origins['paths'], list)):
            return 'watched distribution import could not be verified'
        paths = origins['paths'] if origins['file'] is None else [origins['file'], *origins['paths']]
        pathRoot = Path(installed[1])
        if not paths or any(not isinstance(path, str) or not Path(path).is_absolute()
                            or not Path(path).resolve().is_relative_to(pathRoot) for path in paths):
            return f'{name} was imported from outside its trusted installation'
    return ''
