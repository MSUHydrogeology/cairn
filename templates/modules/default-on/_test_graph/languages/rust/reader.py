# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the Rust source reader.

Promises:
- Recognize ``test_*.rs`` files, name cases from function declarations, and recognize ignore attributes.
- Use the shared Rust reader for source facts, snapshot inputs, links and calls by function.
"""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().rust
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.rs', begins='test_')
snapshot_inputs = _source.snapshot_inputs
snapshot_sources = _source.snapshot_sources
complete_snapshot = _source.complete_snapshot
source_bindings = _source.source_bindings


_CASES = scan.Cases(re.compile(r'#\s*\[\s*(?:cfg_attr\s*\(.*?)?\bignore\b'),
                    scan.case_pattern(_source.FUNCTION_PATTERN))

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)
