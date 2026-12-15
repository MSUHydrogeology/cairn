# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the MATLAB source reader."""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().matlab
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.m', begins='test', ends='test', support_prefixes=('+', '@'))
complete_snapshot = _source.complete_snapshot
source_bindings = _source.source_bindings
matlab_declarations = _source.matlab_declarations


_FUNCTION_CASE = scan.case_pattern(r'function\b\s*(?:[^=(]*=\s*)?(?P<name>[A-Za-z]\w*)', '{stem}/{name}')


def _case_name(code, first, last, path):
    """Name a test as MATLAB does, ``<file>/<function>``; the file's own main function is no test."""
    name = _FUNCTION_CASE(code, first, last, path)
    stem, _, function = (name or '').partition('/')
    return None if name is None or function == stem else name


_CASES = scan.Cases(re.compile(r'\bassume\w*\s*\('), _case_name, case_depth=None)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER,
                      header=_source.header_comments)
_reader.install(__name__)


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Mark private folder definitions and add literal MATLAB calls to the test names.

    Promises:
    - Preserve the reader's ordinary facts, refuse opaque input and keep private definitions private.
    - Include names that literal code calls in the test names the selector uses.
    """
    result = _reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)
    if result is not None and 'private' in path.split('/')[:-1]:
        result['public'] = set()
    if result is not None and isTest:
        calls, _own, _partial = _source.source_references(raw)
        result['names'].update(name.rsplit('.', 1)[-1] for name in calls)
    return result
