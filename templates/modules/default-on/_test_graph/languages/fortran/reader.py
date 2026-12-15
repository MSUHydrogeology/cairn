# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the Fortran source reader.

Promises:
- Recognize ``test_*.f90`` files and name test cases from their ``cairn_begin`` calls.
- Recognize ``cairn_skip`` forms and use the shared Fortran reader for definitions, snapshot links and procedure calls.
"""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().fortran
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.f90', begins='test_')
snapshot_sources = _source.snapshot_sources
complete_snapshot = _source.complete_snapshot
source_bindings = _source.source_bindings


_SUBROUTINE = re.compile(_source.PROCEDURE_PREFIX + r'subroutine\s+\w+', re.IGNORECASE)
_BEGIN = re.compile(r'\bcall\s+cairn_begin\s*\(\s*(?P<q>[\'"])(?P<name>[^\'"]*)(?P=q)', re.IGNORECASE)


def _case_name(code, first, last, path):
    """Name a case as the harness reports it."""
    if not _SUBROUTINE.match(code[first - 1]):
        return None
    names = [found['name'] for line in code[first:last] if line for found in _BEGIN.finditer(line)]
    return names[0] if len(names) == 1 else None


_CASES = scan.Cases(re.compile(r'\bcall\s+cairn_skip\s*\(', re.IGNORECASE), _case_name, case_depth=1)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)
