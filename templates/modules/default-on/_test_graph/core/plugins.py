# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bundled test file ownership for the promise graph.

The declarations a file makes (``Promises:``, ``Guards:``, ``Calls:``) are read by the file's language reader
(``languages/<name>/reader.py``), not here.

Each language declares its own file-naming rules (``languages.test_files``); this module only asks.

Promises:
- Resolve test ownership from each language's declared rules and the configured scopes.
- Name the source suffix a configured plugin reads.
"""

from .. import languages


def in_support_folder(plugin, relative_path):
    """Classify a slash-separated file path relative to the plugin's tests scope.

    Promises:
    - Return whether a directory component starts with one of the plugin's support prefixes.
    """
    return bool(plugin.support_prefixes) and any(
        folder.startswith(plugin.support_prefixes) for folder in relative_path.split('/')[:-1])


def test_plugin(path, tests_prefix, settings):
    """Name a file's matching enabled test plugin, if any.

    Promises:
    - Return the enabled plugin whose scope holds the path and whose naming rule accepts its name, else None.
    """
    name = path.rsplit('/', 1)[-1]
    if not path.startswith(tests_prefix):
        return None
    for key, entry in settings.items():
        prefix = entry['tests'] + '/'
        plugin = languages.test_files(key)
        if (path.startswith(prefix) and plugin.test_name(name)
                and not in_support_folder(plugin, path[len(prefix):])):
            return key
    return None


def source_plugin(path, settings):
    """Find the enabled reader for a source file's declaration syntax."""
    for key in settings:
        plugin = languages.test_files(key)
        if plugin.declaration_extension and path.endswith(plugin.declaration_extension):
            return plugin
    return None
