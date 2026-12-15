# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the Java source reader.

Promises:
- Recognize Java files with a stem ending in ``test`` and name cases from their void methods.
- Recognize annotation and assumption skip forms and use the shared Java reader for snapshot links and static calls.
"""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().java
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.java', ends='test')
complete_snapshot = _source.complete_snapshot
source_bindings = _source.source_bindings


_CASES = scan.Cases(
    re.compile(r'@(?:Disabled|Enabled)\w*|\b(?:Assumptions\s*\.\s*)?(?:assume(?:True|False|That)|abort)\s*\('),
    scan.case_pattern(_source.MODIFIERS + r'void\s+(?P<name>[\w$]+)\s*\('),
    case_depth=1,
)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)
