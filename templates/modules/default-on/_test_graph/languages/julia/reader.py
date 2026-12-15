# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the Julia source reader."""

import re

from .. import TestFiles, source_package
from ...core import scan

_source = source_package().julia
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.jl', begins='test_')
snapshot_sources = _source.snapshot_sources
snapshot_inputs = _source.snapshot_inputs
complete_owners = _source.complete_owners
complete_snapshot = _source.complete_snapshot


_CASES = scan.Cases(
    re.compile(r'@test_(?:skip|broken)\b'), scan.case_pattern(r'@testset\s+"(?P<name>[^"\\$]*)"\s+begin\b'),
    skip_reason=False,
)

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Summarize Julia graph facts.

    Promises:
    - Keep qualified module members and include dotted name references when the file is read as a test.
    - For a source file, give each definition its own Julia call spellings for resolving literal includes.
    - Return None when the shared reader refuses the source.
    """
    result = _source.add_module_members(
        _reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest), raw)
    if result is not None and isTest:
        result['chains'] = _source.source_chains(raw)
    elif result is not None:
        result['readerCallRefs'] = _source.function_calls(raw)
    return result
