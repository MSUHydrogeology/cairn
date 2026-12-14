# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph adapter for the C source reader."""

import re

from .. import TestFiles, build, launch, source_package
from ...core import scan

_source = source_package().c
PLUGIN = _source.PLUGIN
TEST_FILES = TestFiles('.c', begins='test_')


C_CASES = scan.Cases(re.compile(r'\bCAIRN_SKIP\s*\('), scan.case_pattern(r'CAIRN_CASE\s*\(\s*(?P<name>\w+)\s*\)'))

_reader = scan.Reader(plugin=PLUGIN, suffix=_source.TABLE.suffix, parse=_source.SOURCE_READER.parse,
                      private_reach=True, language=_source.TABLE, cases=C_CASES, source=_source.SOURCE_READER)
_reader.install(__name__)


def include_roots(config, plugin):
    """Return the compiler's ordered include roots from the graph configuration.

    Promises:
    - Return the configured setup folder, project roots and harness in compiler order.
    """
    roots = []
    if 'setup' in config.get('plugins', {}).get(plugin, {}):
        roots.append(launch.folder(config, plugin))
    roots.extend(entry['path'] for entry in config.get('roots', ()))
    if 'toolFolder' in config:
        roots.append(launch.tool_file(config, build.HARNESS))
    return roots


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Summarize C graph facts.

    Promises:
    - Supply configured compiler include roots when summarizing tests.
    - Preserve the source reader's refusal and the graph's test facts.
    """
    roots = include_roots(config, PLUGIN) if isTest else ()
    return _reader.summarize(path, raw, {'includeRoots': roots}, needles, declarations=declarations, isTest=isTest)
