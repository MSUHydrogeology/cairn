# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bundled test file ownership for the promise graph.

The declarations a file makes (``Promises:``, ``Guards:``, ``Calls:``) are read by the file's language reader
(``languages/<name>/reader.py``), not here.

Promises:
- Resolve test ownership from built-in plugin rules and configured scopes.
- Name the source suffix a configured plugin reads.
"""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Plugin:
    test_name: Callable[[str], bool]
    declaration_extension: str = ''
    support_prefixes: tuple[str, ...] = ()


def _pytest_test(name):
    return name.endswith('.py') and (name.startswith('test_') or name.endswith('_test.py'))


def _native_test(suffix, *, begins='', ends=''):
    """Return the name test of a native plugin: a ``suffix`` file whose stem begins or ends with the given text.

    The comparison ignores case, as MATLAB's ``test*.m`` and ``*Test.m`` always did.
    """
    def test(name):
        stem = name.removesuffix(suffix).casefold()
        return name.endswith(suffix) and bool(
            (begins and stem.startswith(begins)) or (ends and stem.endswith(ends)))
    return test


PLUGINS = {
    'pytest': Plugin(_pytest_test),
    'matlab': Plugin(_native_test('.m', begins='test', ends='test'), '.m', support_prefixes=('+', '@')),
    'javascript': Plugin(_native_test('.js', ends='.test'), '.js'),
    'julia': Plugin(_native_test('.jl', begins='test_'), '.jl'),
    'rust': Plugin(_native_test('.rs', begins='test_'), '.rs'),
    'r': Plugin(_native_test('.R', begins='test-'), '.R'),
    'c': Plugin(_native_test('.c', begins='test_'), '.c'),
    'cpp': Plugin(_native_test('.cpp', begins='test_'), '.cpp'),
    'fortran': Plugin(_native_test('.f90', begins='test_'), '.f90'),
    'java': Plugin(_native_test('.java', ends='test'), '.java'),
}


def in_support_folder(plugin, relative_path):
    """Classify a slash-separated file path relative to the plugin's tests scope.

    Promises:
    - Return whether a directory component starts with one of the plugin's support prefixes.
    """
    return bool(plugin.support_prefixes) and any(
        folder.startswith(plugin.support_prefixes) for folder in relative_path.split('/')[:-1])


def test_plugin(path, tests_prefix, settings):
    """Name a file's matching configured test plugin, if any."""
    name = path.rsplit('/', 1)[-1]
    if not path.startswith(tests_prefix):
        return None
    if PLUGINS['pytest'].test_name(name):
        return 'pytest'
    for key, entry in settings.items():
        prefix = entry['tests'] + '/'
        plugin = PLUGINS[key]
        if (path.startswith(prefix) and plugin.test_name(name)
                and not in_support_folder(plugin, path[len(prefix):])):
            return key
    return None


def source_plugin(path, settings):
    """Find the enabled reader for a source file's declaration syntax."""
    for key in settings:
        plugin = PLUGINS[key]
        if plugin.declaration_extension and path.endswith(plugin.declaration_extension):
            return plugin
    return None
