# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The contract for source facts.

A plugin's ``summarize(path, raw, config, declarations=...)`` returns one
mapping from supplied source, or None for refused input. All code summaries
name their ``path`` and ``kinds`` (qualified name to class or function),
``topDefs``, ``topNames``, and ``public``. They retain definition names used as
``refs``, optional literal path ``loads``, and available ``definitionSpans``
and ``refLines``. Spans are inclusive 1-based lines. A Python reference line
is the first occurrence of that name in the definition or module scope.

``imports`` holds statement-level bindings. ``importAlternatives`` retains
multiple possible bindings, ``allImports`` includes nested bindings, and
``chains`` holds sequences of names in attribute reads. ``exports`` lists
explicit public names. ``commands`` holds declared command-line entry names
and ``calls`` exact paths named in a source declaration.

``moduleReferences`` holds ``(bound, candidates, member, ordered, local)``
with dotted module candidates. ``pathReferences`` holds
``(bound, candidates, member, ordered, missing)``, with each candidate
``(path, target, by_names)``. The path identifies the input to check and
the target identifies a related source when known. An empty target marks
an unresolved input that leaves later candidates eligible. None is a
whole-file input. The ``missing`` policy is ``partial``, ``ignore``, or
``unavailable``. A plugin sets ``readerPartial`` when some references
remain unsettled.

For source callers, ``pathReferenceOwners`` maps a local path reference's
position in the list to its enclosing definition. ``readerCallRefs`` records
the call spellings within each definition for resolving those paths.

When requested, ``declarations`` maps module or definition keys to promise
text. It is separate from source references and names no test policy.

Promises:
- Give every plugin the same source byte ceiling, promise unit names and opaque Python errors.
- Recognize the member part of a qualified source or guard name.
"""

import re
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache, wraps


# The unit key of a file's own promise block, and the suffix of a definition's.
MODULE_PROMISE_UNIT = '@__promises__'
PROMISE_SUFFIX = '#promises'

# A file over this many bytes is opaque.
SIZE_LIMIT_BYTES = 2 * 1024 * 1024

# A dotted member name a test may spell after a file path (``tests/a.py::member``), in any language.
MEMBER_NAME = re.compile(r'\.?[A-Za-z_]\w*!?(?:\.[A-Za-z_]\w*!?)*')

# What reading a file may raise when it cannot be read as its language: the file is then opaque.
OPAQUE_ERRORS = (
    SyntaxError,
    ValueError,
    UnicodeDecodeError,
    RecursionError,
    MemoryError,
)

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
