# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the JavaScript source reader.

Promises:
- Recognize ``*.test.js`` files and name cases from literal ``test`` and ``it`` titles.
- Recognize skip and todo forms and use the shared JavaScript reader for source facts.
"""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().javascript
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.js', ends='.test')


_CASES = scan.Cases(
    re.compile(r'\b[\w$]+\s*\.\s*(?:skip|todo)\s*\(|\b(?:skip|todo)\s*:'),
    scan.case_pattern(r'(?:test|it)\s*(?:\.\s*(?:skip|todo|only)\s*)?\(\s*(?P<q>[\'"`])(?P<name>[^\'"`\\$]*)(?P=q)'),
)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)
