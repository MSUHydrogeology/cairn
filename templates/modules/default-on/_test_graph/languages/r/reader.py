# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the R source reader.

Promises:
- Recognize ``test-*.R`` files and name cases from literal ``test_that`` titles.
- Recognize skip calls and use the shared R reader for source facts.
"""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().r
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.R', begins='test-')


_CASES = scan.Cases(
    re.compile(r'\bskip(?:_\w+)?\s*\('),
    scan.case_pattern(r'(?:testthat\s*::\s*)?test_that\s*\(\s*(?P<q>["\'])(?P<name>[^"\'\\]*)(?P=q)'),
)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)
