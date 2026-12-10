# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run the whole graph through a project's launcher (``test_graph.py run --launcher NAME``).

A launcher is a program the host chose (a remote shell, a container, a test VM). The core hands it the whole ``run``
command and the exact commit it was run at, and the graph then runs wherever the launcher puts it, with that host's own
store, roster, refusals and certification. This machine saves nothing from it: ``status``, ``certify`` and
``releasable`` read only results this host's own graph made. What a launcher returns (an exit code and text) is
outside input.

The program is named by the host setting ``CAIRN_LAUNCHER_<NAME>`` (capitals, ``-`` as ``_``), never by project
settings, and the name must be listed in ``[tool.test_graph] launchers``. The launcher is run as
``LAUNCHER identity`` (one JSON line: ``name``, ``host`` and ``sha256``, the hash of the file itself) and as
``LAUNCHER run COMMIT -- ARGUMENT ...`` (the ``run`` arguments), in the working tree, with only the environment
``native.child_env`` builds.

Promises:
- Refuse a launcher that is not listed, has no host setting, is not an absolute, plain, executable file outside the
  working tree, or answers ``identity`` without its name, a host and the hash of the file it is.
- Read the launcher's hash before its first run, the identity query included, and again after the run; a changed
  file gives no pass.
- Save nothing and certify nothing from what the launcher returns.
"""

import json
import os
import re
from pathlib import Path

_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,39}\Z')
_LIMITS = {'seconds': 24 * 3600, 'output': 256 << 20}
_ASK = {'seconds': 60, 'output': 1 << 20}


def setting(name):
    """Return the host setting that names launcher ``name``."""
    return 'CAIRN_LAUNCHER_' + name.upper().replace('-', '_')


def resolve(name, root, config):
    """Return the launcher's path after the listing, the setting and the file checks; refuse otherwise."""
    if not _NAME.fullmatch(name) or name not in config.get('launchers', ()):
        raise ValueError(f'launcher {name[:40]} is not listed in [tool.test_graph] launchers')
    given = os.environ.get(setting(name))
    if not given:
        raise ValueError(f'launcher {name}: {setting(name)} is unset: name the launcher on the host')
    path = Path(given)
    try:
        resolved = path.resolve(strict=True)
        if (not path.is_absolute() or resolved != path or not path.is_file() or not os.access(path, os.X_OK)):
            raise ValueError(f'launcher {name}: {setting(name)} must name an absolute, plain, executable file')
        if path.is_relative_to(Path(root).resolve()):
            raise ValueError(f'launcher {name} lies inside the checkout')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'launcher {name} is absent') from error
    return path


def _ask(path, shared):
    code, output, _ = shared.run_child([str(path), 'identity'], shared.child_env(), Path('/'), _ASK)
    try:
        answer = json.loads(output.decode('utf-8'))
    except (ValueError, UnicodeError):
        answer = None
    return code, answer


def check_identity(name, path, shared):
    """Ask the launcher who it is; return its host. It must answer its name, a host and the hash of its own file."""
    digest = shared.file_sha256(path)
    try:
        code, answer = _ask(path, shared)
    except ValueError as error:
        raise ValueError(f'launcher {name}: {error}') from error
    if (code or not isinstance(answer, dict) or set(answer) != {'name', 'host', 'sha256'}
            or answer['name'] != name or answer['sha256'] != digest
            or not isinstance(answer['host'], str) or not answer['host'].isprintable() or not answer['host']):
        raise ValueError(f'launcher {name} did not answer its name, host and file hash (identity missing)')
    return answer['host'], digest


def run(name, root, config, commit, arguments, out, err):
    """Run the ``run`` arguments through launcher ``name`` at ``commit``; return its exit code."""
    from ..languages import native as shared  # noqa: PLC0415 (the shared launch code; imported when a launcher runs)
    path = resolve(name, root, config)
    host, digest = check_identity(name, path, shared)
    print(f'launcher {name}: running the graph on {host}; nothing from it is saved here', file=err)
    code, output, _ = shared.run_child([str(path), 'run', commit, '--', *arguments], shared.child_env(), Path(root),
                                       _LIMITS, echo=getattr(err, 'buffer', None))
    if not hasattr(err, 'buffer'):
        err.write(output.decode('utf-8', 'replace'))
    if shared.file_sha256(path) != digest:
        raise ValueError(f'launcher {name} changed while it ran; no pass')
    return code


def forwarded(args):
    """Return the ``run`` arguments of the parsed command line, as the launcher's host will read them."""
    words = []
    for flag, attribute in (('--full', 'full'), ('--retry', 'retry'), ('--preview', 'preview'),
                            ('--resume', 'resume'), ('--new-environment', 'new_environment')):
        if getattr(args, attribute):
            words.append(flag)
    for flag, attribute in (('--maintainer-approved', 'maintainer_approved'), ('-n', 'workers'),
                            ('--spot', 'spot'), ('--seed', 'seed')):
        if getattr(args, attribute) is not None:
            words += [flag, str(getattr(args, attribute))]
    if args.files is not None:
        words += ['--files', *args.files]
    return words

