# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The language readers of the test graph, and the one lookup that names a path's reader.

Each reader is a module (``python/reader.py``, ``matlab/reader.py``, ``markdown/reader.py``) that turns a file into the
facts ``core/facts.py`` describes. It sets ``ROLE`` to ``'code'`` for source files or ``'document'`` for prose files
that carry declarations. The core asks ``reader_for(path)`` and never tests a file suffix itself. A reader that is
configured per project (MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran, Java) also sets ``PLUGIN`` to its plugin name; ``reader_for`` stays
configuration-free and the core skips such a reader unless ``config['plugins']`` holds that name, so a ``.m``, ``.js``,
``.jl``, ``.rs``, ``.R``, ``.c``, ``.cpp``, ``.f90`` or ``.java`` file in a project without the plugin stays data. The native readers are rows of the table in ``scan.py``. This module also holds the memo a command shares among its readers.

A language that runs tests also has a runner, ``languages/<name>/runner.py``, which ``core/runner.py`` describes. The
core asks ``runner_for(backend)`` when it runs a batch and never names a test framework itself.

Promises:
- ``reader_for`` returns the reader that handles a path, or None for a path no reader reads.
- ``runner_for`` returns the runner of a registered test backend and refuses a backend with none.
- ``reuse_source_analysis`` makes the readers' memoized facts live for one command and drops them after it.
- ``summarize`` memoizes per-file reader ``summarize`` facts inside ``reuse_source_analysis`` by file bytes, frozen reader settings, ``needles``, ``declarations``, and ``isTest``.
"""

import importlib
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache, wraps

_SOURCE_ANALYSIS = ContextVar('graph_source_analysis', default=None)
_READERS = []  # the readers, loaded on the first lookup
_RUNNER_FOLDERS = {'pytest': 'python', 'matlab': 'matlab', 'javascript': 'javascript', 'julia': 'julia',
                   'rust': 'rust', 'r': 'r', 'c': 'c', 'cpp': 'cpp', 'fortran': 'fortran', 'java': 'java'}  # each test backend's language folder


def reader_for(path):
    """Return the reader module that handles ``path``, or None.

    Parameters
    ----------
    path : str
        A repository path, with ``/`` separators.

    Returns
    -------
    module or None
        The Python reader for a ``.py`` path, the MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran or Java reader
        for a ``.m``, ``.js``, ``.jl``, ``.rs``, ``.R``, ``.c``, ``.cpp``, ``.f90`` or ``.java`` path (a project reads it only with that plugin), the Markdown reader for a ``.md`` or ``.ipynb`` path, else None.
    """
    if not _READERS:
        from .c import reader as c  # noqa: PLC0415 (the readers import this module)
        from .cpp import reader as cpp  # noqa: PLC0415
        from .fortran import reader as fortran  # noqa: PLC0415
        from .java import reader as java  # noqa: PLC0415
        from .javascript import reader as javascript  # noqa: PLC0415
        from .julia import reader as julia  # noqa: PLC0415
        from .markdown import reader as markdown  # noqa: PLC0415
        from .r import reader as r  # noqa: PLC0415
        from .matlab import reader as matlab  # noqa: PLC0415
        from .python import reader as python  # noqa: PLC0415
        from .rust import reader as rust  # noqa: PLC0415
        _READERS.extend((python, matlab, javascript, julia, rust, r, c, cpp, fortran, java, markdown))
    for reader in _READERS:
        if reader.handles(path):
            return reader
    return None


def runner_for(backend):
    """Return the runner module of a test backend, loaded when it is first asked for.

    Parameters
    ----------
    backend : str
        A registered test backend: ``'pytest'``, ``'matlab'``, ``'javascript'``, ``'julia'``, ``'rust'``, ``'r'``, ``'c'``, ``'cpp'``, ``'fortran'`` or ``'java'``.

    Returns
    -------
    module
        ``languages/<name>/runner.py``, which offers the interface ``core/runner.py`` describes.

    Raises
    ------
    ValueError
        If the backend has no runner.
    """
    folder = _RUNNER_FOLDERS.get(backend)
    if folder is None:
        raise ValueError('the selected runner plugin has no launcher')
    return importlib.import_module(f'.{folder}.runner', __package__)


@contextmanager
def reuse_source_analysis():
    """Share source facts across the nested analyses of a single command."""
    if _SOURCE_ANALYSIS.get() is not None:
        yield
        return
    token = _SOURCE_ANALYSIS.set({})
    try:
        yield
    finally:
        _SOURCE_ANALYSIS.reset(token)


def source_fact(function):
    """Memoize a read-only source fact only inside an active analysis."""
    @wraps(function)
    def read(*args, **kwargs):
        analysis = _SOURCE_ANALYSIS.get()
        if analysis is None:
            return function(*args, **kwargs)
        cached = analysis.get(function)
        if cached is None:
            cached = analysis[function] = cache(function)
        return cached(*args, **kwargs)
    return read


_READER_CONFIG_KEYS = ('hash', 'testsPrefix', 'rootFiles', 'kinds', 'packagePrefix', 'packageName', 'plugins')


def _freeze_config_value(value):
    """Turn nested reader settings into a deterministic hashable structure."""
    if isinstance(value, dict):
        return tuple((key, _freeze_config_value(item)) for key, item in sorted(value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_config_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return tuple(sorted((_freeze_config_value(item) for item in value), key=repr))
    return value


def _reader_config_key(config):
    """Freeze only the table fields that can affect reader ``summarize`` outputs."""
    return tuple((key, _freeze_config_value(config.get(key))) for key in _READER_CONFIG_KEYS)


def summarize(reader, path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return ``reader.summarize`` for the supplied inputs, memoized inside ``reuse_source_analysis``.

    Promises:
    - Return the reader's ``summarize`` result for the given file bytes, frozen reader settings,
      frozen ``needles``, ``declarations`` flag, and ``isTest`` flag.
    - Memoize only within an active ``reuse_source_analysis`` scope and drop all entries when it ends.
    """
    analysis = _SOURCE_ANALYSIS.get()
    if analysis is None:
        return reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)
    bucket = analysis.get('summarize')
    if bucket is None:
        bucket = analysis['summarize'] = {}
    key = (
        reader.__name__, path, raw, _reader_config_key(config),
        frozenset(needles), bool(declarations), bool(isTest),
    )
    if key in bucket:
        return bucket[key]
    summary = reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)
    bucket[key] = summary
    return summary
