# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Source facts shared by independent tools. Readers inspect bytes without executing them."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache, wraps

PACKAGE_FILES = (
    '__init__.py', 'facts.py', 'scan.py', 'python_syntax.py', 'python.py', 'matlab.py',
    'javascript.py', 'julia.py', 'rust.py', 'r.py', 'c.py', 'cpp.py', 'fortran.py',
    'java.py', 'markdown.py', 'resolver.py',
)
FACTS_FORMAT = 7
_SOURCE_ANALYSIS = ContextVar('source_analysis', default=None)


@contextmanager
def reuse_source_analysis():
    """Promises:
    - Share parsed source within one operation, including nested lookups, then discard it.
    """
    if _SOURCE_ANALYSIS.get() is not None:
        yield
        return
    token = _SOURCE_ANALYSIS.set({})
    try:
        yield
    finally:
        _SOURCE_ANALYSIS.reset(token)


def source_fact(function):
    """Promises:
    - Reuse a read-only source fact for equal arguments only inside an active analysis.
    """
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


def reader_for(path):
    """Promises:
    - Return the source plugin for a relative path, or None when none handles it.
    - Leave file selection and execution to the caller.
    """
    for plugin in (python, matlab, javascript, julia, rust, r, c, cpp, fortran, java, markdown):
        if plugin.handles(path):
            return plugin
    return None


# The checked loader binds each member on this package before executing it.
from . import python, matlab, javascript, julia, rust, r, c, cpp, fortran, java, markdown
