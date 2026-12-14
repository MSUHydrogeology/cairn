# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the C++ source reader."""

from .. import TestFiles, source_package
from ...core import scan
from ..c.reader import C_CASES, include_roots

_source = source_package().cpp
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.cpp', begins='test_')


_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=C_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Summarize C++ graph facts.

    Promises:
    - Supply configured compiler include roots when summarizing tests.
    - Preserve the source reader's refusal and the graph's test facts.
    """
    roots = include_roots(config, PLUGIN) if isTest else ()
    return _reader.summarize(path, raw, {'includeRoots': roots}, needles, declarations=declarations, isTest=isTest)
